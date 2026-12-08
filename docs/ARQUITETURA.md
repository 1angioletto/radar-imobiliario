# Radar Imobiliário — Arquitetura e histórico

> Estado em **07/12/2026**. Branch `feat/coleta-rapida-e-novo-frontend` (ainda não
> enviada ao GitHub). Produção no projeto GCP `radar-imobiliario`.

Produto de inteligência imobiliária: coleta anúncios todo dia, compara cada
imóvel com o preço/m² mediano da própria região e vende o acesso por **módulos**
(Venda, Aluguel) e **cidades**, com login e planos.

| | Endereço |
|---|---|
| Site | https://radar-imobiliario-726278936008.us-central1.run.app (e a URL antiga `radar-imobiliario-mufduqpw3q-uc.a.run.app`) |
| API | https://radar-api-726278936008.us-central1.run.app (`/docs` para a documentação interativa) |
| Login | `/entrar` · Painel de administração: `/admin` |

---

## 1. Visão geral

```mermaid
flowchart LR
  subgraph Coleta diária
    SCH[Cloud Scheduler<br/>radar-coleta-diaria<br/>03:00 Brasília] --> JOB[Cloud Run Job<br/>radar-coleta<br/>Chromium headless]
    JOB <-->|históricos *_historico.csv| GCS[(Cloud Storage<br/>real-estate-raw-dev/estado)]
    JOB -->|anúncios| OLX((OLX))
  end

  JOB -->|CSV → stage → MERGE| RAW[(BigQuery<br/>raw_olx_historico)]
  RAW --> VL[vw_liquidez_bairros<br/>termômetro]
  RAW --> VO[vw_oportunidades_web<br/>score · rentabilidade]
  VL --> VO
  VO -->|materializa| TB[(tb_oportunidades_web)]

  subgraph Produto
    WEB[Site Next.js 16<br/>Cloud Run radar-imobiliario] -->|token Firebase| API[API FastAPI<br/>Cloud Run radar-api]
    WEB -->|e-mail e senha| IDP[Identity Platform<br/>Firebase Auth]
    API -->|valida token| IDP
    API -->|contas · planos · convites| FS[(Firestore)]
    API -->|consultas parametrizadas| TB
    API --> VL
    API -->|analista IA| VX[Vertex AI Gemini]
  end
```

**Fluxo de um dia**
1. 03:00 o Scheduler dispara o job `radar-coleta`.
2. O job baixa o estado (históricos) do Cloud Storage, coleta cada alvo × cidade,
   compara com o histórico (novos / atualizados / removidos), sobe para o BigQuery
   e devolve o estado atualizado.
3. No fim rematerializa `tb_oportunidades_web`. O site reflete na hora seguinte
   (cache de 1 h da API) ou no próximo deploy/revisão.

---

## 2. Componentes

### 2.1 Coleta — `pipelines/radar_pipeline`

| Arquivo | Papel |
|---|---|
| `config.py` | Cidades (`CIDADES`), alvos (`TIPOS`, `TIPOS_ATIVOS`), limites (`RADAR_MAX_PAGINAS_LISTAGEM`=50, `RADAR_MAX_DETALHES`, `RADAR_FRACAO_MINIMA`=0,6) |
| `portais/olx.py` | **Modo listagem**: lê os ~50 anúncios estruturados embutidos em cada página de resultados (payload RSC do Next.js). Página do anúncio lida pelo JSON `initial-data` (descrição, coordenadas, CEP) |
| `portais/vivareal.py` | **Modo listagem** (desde 07/12/2026): 30 anúncios estruturados por página, todos com coordenadas. Busca com mais de 1.500 anúncios (limite de 50 páginas do portal) é **dividida por faixa de preço** (`precoMinimo`/`precoMaximo`); para no `totalCount`; 404 = cidade sem cobertura (Lagarto). Detalhe (JSON-LD) só para descrição e data de criação |
| `portais/base.py` + `zapimoveis/imovelweb/chavesnamao.py` | Modo antigo (abre anúncio por anúncio) — portais **experimentais, nunca validados** |
| `comum/dados_embutidos.py` | Extrai JSON de páginas Next.js |
| `comum/validacao.py` | Faixas plausíveis por (tipo, finalidade); quarentena; saneamento de área |
| `comum/snapshot.py` | Compara coletas: novos, atualizados (ignora `data_coleta`), removidos (só ativos) |
| `runner.py` | Orquestra a coleta; aba nova por cidade; repete página vazia (3×); **cidade incompleta não gera removidos**: voltou com < 60% do estoque ativo recente (visto nos últimos 14 dias) ou bateu no teto de 50 páginas |
| `enriquecer.py` | Backfill de descrição/coordenadas com checkpoint (`python -m radar_pipeline enriquecer`) |
| `upload.py` | CSV → GCS → stage → `MERGE` em `raw_olx_historico`; desativa só os IDs do arquivo de removidos; `subir --historico` para carga retroativa; normaliza datas |
| `estado.py` | Baixa/envia os `*_historico.csv` de `RADAR_ESTADO_GCS` (container efêmero); envia só os que a execução alterou (jobs em paralelo) |
| `materializar.py` | Recria `tb_oportunidades_web` |
| `cli.py` | `coletar`, `subir`, `enriquecer`, `materializar`, `full` (um alvo com falha não derruba os outros) |
| `Dockerfile` | Imagem do Playwright 1.60 + Chromium headless "novo" (`channel=chromium`, `--disable-gpu`) |

**Alvos de coleta** (`categoria[_aluguel]`): `casas`, `terrenos`, `apartamentos`,
`casas_aluguel`, `apartamentos_aluguel`.

**Cidades**: Boituva, Sorocaba, Itu (⚠️ URL errada — a OLX devolve a região; o
robô detecta e pula), Tatuí, Porto Feliz, Cerquilho (SP) e Lagarto (SE).

**Desempenho**: Boituva/casas — de ~3h46 (≈15 s/anúncio, abrindo cada página)
para **~2 min para 1.273 anúncios** (listagem) + ~5 s por anúncio enriquecido.

### 2.2 Dados — BigQuery `radar-imobiliario.real_estate` (US)

| Objeto | Tipo | Conteúdo |
|---|---|---|
| `raw_olx_historico` | tabela | Histórico de todos os anúncios (todos os portais; coluna `fonte`), com `ativo`, `data_publicacao`, `data_primeira_captura`, `data_ultima_captura`, `preco_anterior`, `finalidade` |
| `raw_*_stage`, `raw_olx_novos/atualizados/removidos` | tabelas | Cargas e eventos por execução |
| `vw_liquidez_bairros` | view | Termômetro por bairro e por cidade (`infra/bigquery/00_…sql`) |
| `vw_oportunidades_web` | view | Lógica de oportunidades (`infra/bigquery/01_…sql`) |
| `tb_oportunidades_web` | tabela | Materialização da view (o app lê daqui; `02_…sql`) |

A expiração de 60 dias (herança do modo sandbox, que apagou tudo em setembro)
**foi removida** do dataset.

**Regras principais (SQL versionado é a fonte única)**
- **Mediana da região**: mesma finalidade (venda ≠ aluguel) + cidade + tipo +
  bairro (≥ 5 anúncios); senão cidade + tipo.
- **Faixas plausíveis**: descartam área/preço/m² corrompidos (ex.: "1.200 m²" lido como 1,2).
- **Anúncios agrupados** (desde 08/12/2026): o mesmo imóvel na OLX e no VivaReal
  (ou com vários corretores) vira **uma linha** — mesma finalidade, cidade, tipo,
  bairro, área, quartos, banheiros, vagas **e preço exato** (sem bairro, não agrupa).
  Fica o anúncio mais completo (com data, descrição, mais fotos); coordenadas, data
  mais antiga e queda de preço vêm do grupo. Colunas `qtd_anuncios_agrupados`,
  `portais`, `urls_anuncios`. O termômetro também conta o imóvel uma vez.
  Na estreia: 65.017 anúncios → 48.526 imóveis; ~60% dos anúncios da OLX estavam
  também no VivaReal. Preço com tolerância (±3%) foi descartado: encadeava preços
  próximos e juntava lotes diferentes de um mesmo loteamento.
- **Similares**: mesma chave sem o preço — mesmo tipo de imóvel a preços
  diferentes (`possivel_duplicado`, "menor preço entre similares").
- **Rentabilidade bruta** (venda): área × mediana do aluguel/m² (bairro com ≥ 5
  aluguéis, senão cidade) × 12 ÷ preço. Mostrada só entre 2–12% a.a., ≤ 1.000 m²
  e preço/m² até 60% abaixo da região.
- **Termômetro** (`Quente/Morno/Frio`, índice 0–100):
  - *Idade do estoque* (padrão hoje): idade mediana dos anúncios ativos do bairro ÷ a da cidade.
  - *Giro* (liga sozinho com ≥ 6 dias de coleta em 90 dias, ≥ 5 saídas e cidade
    abaixo do teto de ~2.500 anúncios): meses de estoque (< 3 quente, > 6 frio) e
    tempo mediano até sair. Só conta como saída o anúncio visto até 7 dias antes
    de sumir; re-anúncio (mesma chave ativa) não conta. Dias de coleta vêm de
    `raw_olx_stage` (uma carga por execução).
- **Score (0–100)**: preço vs. mediana 45 · queda de preço 15 · confiabilidade 15 ·
  liquidez (termômetro) 10 · exclusividade (duplicados) 10 · tempo anunciado 5.
  Classificação: desconto ≤ 0 → sem oportunidade; ≥ 65 forte; ≥ 45 média; senão fraca.

### 2.3 API — `backend/` (FastAPI, Python 3.12, Cloud Run `radar-api`)

| Rota | Acesso | O que faz |
|---|---|---|
| `GET /api/health` | público | saúde |
| `GET /api/conta` | logado | plano, módulos, cidades, validade, papel |
| `GET /api/imoveis`, `/api/imoveis/{id}`, `/facets`, `/mapa` | plano válido + módulo | listagem paginada, detalhe com composição do score e comparáveis |
| `GET /api/stats`, `/api/bairros`, `/api/liquidez` | plano válido + módulo | KPIs, agregados por bairro, termômetro |
| `POST /api/ia` | plano válido + módulo | analista (Gemini) sobre os dados filtrados |
| `/api/admin/*` | papel `admin` | usuários, convites, catálogo de planos, resumo |

Todas as rotas de dados aceitam `?modulo=venda|aluguel` e filtros (cidades,
bairros, tipos, classificações, score, desconto, busca). Consultas **sempre
parametrizadas**; cache TTL de 1 h com pré-aquecimento.

**Modo local** (`RADAR_FONTE_DADOS=local`): lê os CSVs do pipeline com DuckDB e
executa **o mesmo SQL** do BigQuery traduzido com `sqlglot` — desenvolvimento
sem nuvem; recarrega sozinho quando os CSVs ou o SQL mudam.

### 2.4 Site — `frontend/` (Next.js 16, React 19, Tailwind 4, Cloud Run `radar-imobiliario`)

- **Rotas**: `/entrar` (login), `/venda/…` e `/aluguel/…` (visão geral,
  oportunidades, mapa, regiões, analista IA), `/admin`, `/planos`. `/` é a página de vendas.
- **Módulos**: uma configuração por módulo em `src/lib/modulos.ts` (rótulos,
  formato de preço, KPIs, ordenações) — mesmas páginas e componentes.
- **Bibliotecas**: TanStack Query (cache), nuqs (filtros na URL — links
  compartilháveis), MapLibre (mapa com clusters), Recharts, Radix, Firebase Auth.
- **Destaques de interface**: painel de detalhe do imóvel (galeria, preço/m² vs.
  mediana, rentabilidade, procura no bairro, composição do score, comparáveis),
  termômetro de bairros, modo claro/escuro, layout de celular, fundo animado do
  login (rede de casas e chaves que segue o mouse, canvas sem biblioteca).

### 2.5 Login, planos e administração

```mermaid
sequenceDiagram
  participant U as Usuário
  participant W as Site
  participant F as Firebase Auth
  participant A as API
  participant D as Firestore
  U->>W: e-mail e senha (/entrar)
  W->>F: signIn / createUser
  F-->>W: ID token (renovado sozinho)
  W->>A: GET /api/... (Authorization: Bearer token)
  A->>A: valida assinatura, emissor, audiência, validade
  A->>D: contas/{uid} (cria no 1º acesso: convite ou teste grátis)
  A-->>W: 200 dados · 401 sem login · 402 plano vencido · 403 módulo fora do plano
```

- **Firestore**: `contas/{uid}` (plano, módulos, cidades, validade, ativo, papel),
  `convites/{email}` (plano pré-liberado), `planos/{id}` (catálogo).
- **Novo usuário**: escolhe o perfil no cadastro (`contas/{uid}.segmento`) e ganha 7 dias grátis conforme ele:
  `pessoa` (público final) → Aluguel; `imobiliaria`, `corretor`, `investidor` → Venda + Aluguel.
  O perfil não pode ser trocado pelo usuário (só no `/admin`); contas sem perfil são perguntadas no 1º acesso.
  Links de campanha: `/entrar?perfil=<segmento>`. Público por segmento: filtro no `/admin` ou
  `python -m app.admin listar --segmento pessoa --csv`.
- **Catálogo inicial**: Aluguel (1 cidade), Venda (1 cidade), Imobiliária
  (venda + aluguel, 3 cidades), Investidor (tudo, todas) — 30 dias, preço R$ 0
  até definir. Editável em `/admin` → Planos.
- **Painel `/admin`**: KPIs (usuários, ativos, em teste, vencidos), usuários
  (busca, situação, último acesso, aplicar plano, desativar, promover a admin),
  liberar acesso por e-mail (convite se ainda não tem cadastro), editor de planos.
- **Terminal** (equivalente): `cd backend && python -m app.admin plano|liberar|papel|ver|listar|planos`.
- A checagem é **sempre no servidor**; o admin não consegue tirar o próprio acesso.
- **Venda dos planos**: página de vendas na raiz do site (`/`) e checkout em `/planos`, com assinatura
  mensal ou avulso pelo **Asaas** (Pix, boleto ou cartão). Preço montado pelo cliente: módulo × cidades, desconto
  no pacote Aluguel + Venda e usuários extras (equipe da imobiliária). Detalhes: [PAGAMENTOS.md](PAGAMENTOS.md).

---

## 3. Recursos no GCP (projeto `radar-imobiliario`, `us-central1`)

| Recurso | Nome | Observação |
|---|---|---|
| Cloud Run (serviço) | `radar-imobiliario` | site |
| Cloud Run (serviço) | `radar-api` | API; `RADAR_VIEW_OPORTUNIDADES=tb_oportunidades_web`, CORS dos domínios do site |
| Cloud Run (job) | `radar-coleta` | 2 vCPU, 8 GiB, até 5 h, sem retry; `RADAR_ESTADO_GCS`, `RADAR_TIPOS_ATIVOS`, `RADAR_MAX_DETALHES=300` |
| Cloud Run (job) | `radar-coleta-vivareal` | mesma imagem, `RADAR_PORTAIS_ATIVOS=vivareal`, pausa de 6 s entre páginas, `RADAR_MAX_DETALHES=60`, até 12 h; roda em paralelo à OLX. Bloqueio: espera 2× 5 min; se persistir, descarta a cidade e pula o resto do portal no alvo. `RADAR_CIDADES_ALTERNADAS=sorocaba`: Sorocaba só nos dias pares (dia juliano), por último |
| Cloud Scheduler | `radar-coleta-diaria` | `0 3 * * *` America/Sao_Paulo (OLX) |
| Cloud Scheduler | `radar-coleta-vivareal-diaria` | `0 3 * * *` America/Sao_Paulo (VivaReal) |
| Cloud Storage | `real-estate-raw-dev` | `estado/` (históricos), `olx/` (cargas) |
| BigQuery | `real_estate` (US) | sem expiração de tabelas |
| Firestore | `(default)` nativo | contas, convites, planos |
| Identity Platform | e-mail e senha | domínios autorizados: localhost e os do site |
| Chave de API | "Radar web (login)" | pública por design; restrita a Identity Toolkit/Secure Token e aos domínios do site |
| Service account | `airflow@radar-imobiliario.iam.gserviceaccount.com` | usada pela API e pelo job — **papel Owner (excessivo, ver próximos passos)** |

**Atualizar em produção** (o `gcloud` roda com o Python do WSL: use caminhos Linux):
```bash
gcloud run deploy radar-imobiliario --source frontend --region us-central1   # site
gcloud run deploy radar-api --source backend --region us-central1            # API
gcloud run jobs deploy radar-coleta --source pipelines --region us-central1  # coleta
```
Ordem quando mudar contrato site↔API: **site primeiro, API depois**.

---

## 4. Desenvolvimento local

```bash
# API sem nuvem (dados dos CSVs, mesmo SQL do BigQuery)
cd backend && RADAR_FONTE_DADOS=local uvicorn app.main:app --reload --port 8000
#   sem login (só dev): RADAR_AUTH_OBRIGATORIO=false

# Site (frontend/.env.local, não versionado, aponta para localhost:8000)
cd frontend && npm install && npm run dev

# Coleta manual
cd pipelines && python -m radar_pipeline coletar --portal olx --tipo casas_aluguel --cidades boituva

# Testes
cd backend && pytest        # 19 testes (filtros, modo local/SQL, login e permissões, admin)
cd pipelines && pytest      # 23 testes (parser OLX, validação, snapshots, proteção de removidos)
```

---

## 5. Histórico do que foi feito

| Commit | Entrega |
|---|---|
| `ca56e35` | Coleta pela listagem da OLX (horas → minutos), validação e quarentena, correções de snapshot, lógica de oportunidades versionada em SQL, modo local (DuckDB + sqlglot), novo frontend (Next 16) |
| `4368dad` | Primeiro deploy no Cloud Run; BigQuery restaurado (estava vazio por expiração); correção que escondia ~90% dos terrenos |
| `62567ea` | Módulos venda/aluguel, coleta de aluguel e apartamentos, rentabilidade estimada, termômetro de bairros, upload passa a marcar vendidos como inativos |
| `7ae5aab` | Tempo até sair desconhecido vira NULL |
| `c2ddd6b` · `6b0b3b2` | Coleta diária na nuvem (Cloud Run Job + Scheduler), estado no GCS, proteção contra remoções falsas, 300 enriquecimentos/alvo |
| `0859226` · `b969489` | Login com e-mail e senha, permissões por plano no servidor, aba nova por cidade contra travamento do Chromium |
| `db1e344` | Painel `/admin` e catálogo de planos |
| `9bcc8db` | Fundo animado no login |
| *(07/12)* | Coleta diária validada (04–07/12 sem falhas). Proteções: cidade no teto de páginas e dados velhos não geram removidos; termômetro só conta saídas observadas em até 7 dias e não usa giro em mercados truncados; dias de coleta contados pela stage |

**Correções de dados relevantes no caminho**: bairro errado (título no lugar do
bairro), área "1.200 m²" lida como 1,2, coordenadas 0% → 86% em Boituva,
descrição com menu/banner da OLX, Itu com anúncios de outras cidades, "todo
anúncio atualizado" a cada coleta, inativos removidos de novo, cidade que falha
marcando tudo como removido.

---

## 6. Limitações conhecidas

- **Itu**: URL da OLX errada (falta a sub-região); a cidade é pulada.
- **Teto de 50 páginas** por cidade/alvo (~2.500 anúncios): Sorocaba passa do teto
  em casas, terrenos e apartamentos — cobertura parcial, sem removidos e sem giro
  nesses mercados. Solução futura: fatiar a busca por faixa de preço.
- **Termômetro** pela idade do estoque até haver 6 dias de coleta (≈ 09/12/2026).
- **Rentabilidade** usa a mediana da cidade quando o bairro tem < 5 aluguéis.
- **VivaReal** fica atrás do Cloudflare (proteção anti-robô): a coleta depende do
  navegador não se identificar como automatizado e pode ser bloqueada a qualquer
  momento; também não informa a data de publicação na listagem — o estoque da
  1ª coleta fica com idade desconhecida (views usam a "estreia" de cada fonte).
- **Zap, Imovelweb e Chaves na Mão** existem no código mas nunca foram validados.
- **Service account Owner** para API e job (privilégio excessivo).
- **Pagamento** pronto (Asaas), mas depende da conta e das chaves — ver `docs/PAGAMENTOS.md`.
- **Termos de uso e Privacidade** (`/termos`, `/privacidade`; dados da empresa em
  `frontend/src/lib/empresa.ts`): texto-base, não revisado por advogado. O uso de dados
  dos portais (termos de uso deles) também precisa dessa validação.
- **Sem domínio próprio** (site em `…run.app`) — passo a passo abaixo.

---

## 7. Próximos passos (sugeridos, em ordem)

1. **Cobertura de Sorocaba**: fatiar a listagem por faixa de preço para passar do teto de 2.500.
2. **Avaliador de imóvel** (faixa de preço justo por comparáveis + PDF para captação) — diferencial para imobiliárias.
3. **Alertas** (buscas salvas e queda de preço por e-mail/Telegram) — retenção.
4. ~~Pagamento automático~~ — feito (Asaas, preço por cidade/usuário, `docs/PAGAMENTOS.md`).
5. **Tendência de preço por bairro** (série histórica com a coleta diária; preenche `nivel_valorizacao`).
6. ~~Organizações~~ — feito (contas de equipe: titular + membros).
7. **Operação**: alerta quando o job falhar; service account dedicada com permissões mínimas; corrigir Itu na OLX (o VivaReal já cobre Itu); validar Zap.
8. ~~Enviar a branch ao GitHub e abrir o PR~~ — feito (PR #1, mesclado).
9. **E-mails automáticos** (boas-vindas, fim do teste, plano vencendo) e **domínio próprio**.

### Domínio próprio (quando comprar)
1. Registre em https://registro.br (ex.: `radarimobiliario.com.br`).
2. Verifique o domínio no Google: `gcloud domains verify radarimobiliario.com.br` (abre o Search Console; crie o registro TXT pedido no Registro.br).
3. Ligue ao site (e, se quiser, a API em `api.`):
   ```bash
   gcloud beta run domain-mappings create --service radar-imobiliario --domain radarimobiliario.com.br --region us-central1
   gcloud beta run domain-mappings create --service radar-imobiliario --domain www.radarimobiliario.com.br --region us-central1
   ```
   Crie no Registro.br os registros A/AAAA/CNAME que o comando mostrar; o certificado HTTPS sai sozinho (até ~1 h).
4. **Login**: adicione o domínio em Identity Platform → Configurações → Domínios autorizados.
5. **API**: inclua o domínio no CORS (`RADAR_CORS_ORIGINS` da radar-api) e atualize os links em `marketing/marca.md`.
