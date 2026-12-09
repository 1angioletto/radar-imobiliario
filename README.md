# Radar Imobiliário

> 📐 Arquitetura completa, recursos no GCP, histórico e próximos passos: [docs/ARQUITETURA.md](docs/ARQUITETURA.md)

Inteligência imobiliária orientada por dados: encontra oportunidades de compra comparando preço/m² com a mediana da região, detecta duplicados e analisa liquidez por bairro. Dados no **BigQuery**, IA com **Vertex AI (Gemini)**, deploy em **Cloud Run**.

## Arquitetura

```
radar-imobiliario-app/
├── backend/          # API FastAPI (Python 3.12)
│   ├── app/
│   │   ├── main.py           # app, CORS, health, handler de erros
│   │   ├── config.py         # settings via env vars (prefixo RADAR_)
│   │   ├── schemas.py        # contratos Pydantic
│   │   ├── deps.py           # parsing de filtros (query params)
│   │   ├── routers/          # /api/imoveis, /api/stats, /api/bairros, /api/ia
│   │   └── services/         # BigQuery (queries parametrizadas) e Vertex AI
│   └── tests/
├── frontend/         # Next.js 16 + React 19 + Tailwind 4 + TanStack Query + MapLibre
│   └── src/
│       ├── app/              # dashboard, oportunidades, mapa, regioes, ia
│       ├── components/       # cards, gráficos (Recharts), mapa (Leaflet)
│       ├── context/          # filtros globais compartilhados
│       └── lib/              # cliente da API e formatação pt-BR
├── pipelines/        # Scrapers unificados (radar_pipeline) + DAG Airflow — ver pipelines/README.md
├── infra/bigquery/   # SQL da lógica (view de oportunidades) + materialização
├── App/              # ⚠️ LEGADO: app Streamlit antigo — remover após validar
└── docker-compose.yml
```

Pontos-chave da API: filtros aplicados **no SQL** com queries parametrizadas (nada de baixar 5.000 linhas para filtrar em memória), paginação server-side, cache TTL de 10 min, tratamento de erro do BigQuery com resposta amigável.

## Rodando localmente

### Pré-requisitos
- Python 3.12+ e Node 20+
- Credencial GCP com acesso ao BigQuery e Vertex AI (`gcloud auth application-default login` ou service account)

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # ajuste se necessário
uvicorn app.main:app --reload --port 8000
# Docs interativas: http://localhost:8000/docs
```

### Sem BigQuery: modo local
Lê os CSVs do pipeline (`pipelines/coletores/output/*_historico.csv`) com DuckDB e
executa **o mesmo SQL** do BigQuery (traduzido com sqlglot). Recarrega sozinho
quando os CSVs ou o SQL da view mudam.
```bash
cd backend
RADAR_FONTE_DADOS=local uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
# http://localhost:3000
```

### Docker Compose
```bash
export GOOGLE_APPLICATION_CREDENTIALS=/caminho/sa.json
docker compose up --build
```

### Testes
```bash
cd backend && pytest
```

## BigQuery: criar/restaurar

A lógica está versionada em `infra/bigquery/`, na ordem de execução:

| Arquivo | O que faz |
|---|---|
| `00_vw_liquidez_bairros.sql` | Termômetro por bairro: idade do estoque, saídas, tempo até sair, meses de estoque → Quente/Morno/Frio |
| `01_vw_oportunidades_web.sql` | Preço/m² vs. mediana (venda e aluguel separados), duplicados, rentabilidade estimada, score e classificação |
| `02_materializar_oportunidades.sql` | Congela a view em `tb_oportunidades_web` (o app lê daqui) |

O termômetro usa **idade do estoque** enquanto há poucas coletas e passa sozinho
para **giro** (saídas/mês, tempo até sair) com ≥ 6 coletas em 90 dias — por isso
a coleta precisa ser diária.

⚠️ Em modo **sandbox** (projeto sem faturamento) o BigQuery apaga tabelas após
60 dias. Ative o faturamento e remova a expiração do dataset:
```bash
bq update --default_table_expiration 0 --default_partition_expiration 0 radar-imobiliario:real_estate
```
Depois, recrie tudo:
```bash
cd pipelines
python -m radar_pipeline subir --portal olx --tipo casas --historico   # passado (ativos + inativos)
python -m radar_pipeline subir --portal olx --tipo casas      # última coleta (marca removidos)
python -m radar_pipeline subir --portal olx --tipo terrenos
python -m radar_pipeline subir --portal olx --tipo casas_aluguel
python -m radar_pipeline subir --portal olx --tipo apartamentos_aluguel
bq query --use_legacy_sql=false < ../infra/bigquery/00_vw_liquidez_bairros.sql
bq query --use_legacy_sql=false < ../infra/bigquery/01_vw_oportunidades_web.sql
python -m radar_pipeline materializar                          # tb_oportunidades_web
```

## Deploy no Cloud Run

```bash
# Backend
gcloud run deploy radar-api --source backend \
  --region us-central1 --allow-unauthenticated \
  --set-env-vars RADAR_CORS_ORIGINS=https://SEU-FRONT.run.app

# Frontend (passe a URL pública da API no build)
gcloud run deploy radar-web --source frontend \
  --region us-central1 --allow-unauthenticated \
  --set-build-env-vars NEXT_PUBLIC_API_URL=https://SEU-BACKEND.run.app
```

A service account do serviço `radar-api` precisa dos papéis **BigQuery Data Viewer**, **BigQuery Job User** e **Vertex AI User**.

## Variáveis de ambiente (backend)

| Variável | Default | Descrição |
|---|---|---|
| `RADAR_FONTE_DADOS` | `bigquery` | `local` = DuckDB sobre os CSVs do pipeline |
| `RADAR_PROJECT_ID` | `radar-imobiliario` | Projeto GCP |
| `RADAR_DATASET` | `real_estate` | Dataset BigQuery |
| `RADAR_VIEW_OPORTUNIDADES` | `vw_oportunidades_web` | View de oportunidades |
| `RADAR_MART_BAIRROS` | `mart_bairros_inteligencia` | Mart de bairros |
| `RADAR_VERTEX_LOCATION` | `global` | Região Vertex AI (os Gemini 3.x só existem em `global`) |
| `RADAR_VERTEX_MODEL` | `gemini-3.5-flash` | Modelo principal |
| `RADAR_CORS_ORIGINS` | `http://localhost:3000` | Origens permitidas (separadas por vírgula) |
| `RADAR_CACHE_TTL_SECONDS` | `3600` | TTL do cache de queries |
| `RADAR_WARMUP_HABILITADO` | `true` | Pré-aquece e renova o cache em background |

## Performance

Três camadas mantêm as respostas rápidas:

1. **Tabela materializada** — rode `infra/bigquery/02_materializar_oportunidades.sql` como consulta programada no BigQuery (sugestão: a cada 6h) e aponte `RADAR_VIEW_OPORTUNIDADES=tb_oportunidades_web`. Sem isso, cada consulta recalcula a view inteira.
2. **Cache TTL (1h)** — resultados de cada combinação de filtros ficam em memória.
3. **Warmup em background** — no boot e a cada ~54 min, o backend refaz as consultas sem filtro com refresh forçado, então o cache nunca expira "na mão" do usuário.

## Limpeza pendente (legado)

Após validar a nova estrutura, remova manualmente:
- `App/` (Streamlit antigo + `App/venv/`)
- `venv/` na raiz
- `App/app_backup.py`

## Dívidas técnicas conhecidas

- Os filtros de exibição (aluguel, preço mínimo, "Largato→Lagarto") ainda ficam em `backend/app/services/bigquery.py`; o ideal é movê-los para a view.
- `nivel_valorizacao` está vazio: precisa de série histórica de preço por bairro.
