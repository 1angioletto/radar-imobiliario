# Pipeline de dados — Radar Imobiliário

Pacote unificado `radar_pipeline` que substitui os 6 coletores antigos:
um scraper genérico (Playwright) + adapters por portal + upload BigQuery +
materialização, tudo orquestrável pelo Airflow.

```
pipelines/
├── radar_pipeline/
│   ├── config.py          # cidades, tipos, portais ativos, limites (env vars)
│   ├── cli.py             # python -m radar_pipeline ...
│   ├── runner.py          # loop de coleta genérico
│   ├── upload.py          # CSV → GCS → stage → MERGE raw_olx_historico
│   ├── materializar.py    # refaz tb_oportunidades_web
│   ├── comum/             # parsing, snapshots, Pub/Sub
│   └── portais/           # olx (validado) + zap/vivareal/imovelweb/chavesnamao (experimentais)
├── airflow/dags/radar_dag.py
├── coletores/             # LEGADO (manter até validar; output/ continua sendo usado)
└── uploads_bigquery/      # LEGADO
```

## Uso manual

```bash
source ~/radar-imobiliario-app/venv/bin/activate
cd ~/radar-imobiliario-app/pipelines
pip install -r requirements.txt && playwright install chromium   # uma vez

python -m radar_pipeline coletar --portal olx --tipo casas       # só coleta
python -m radar_pipeline subir --portal olx --tipo casas         # só upload
python -m radar_pipeline full                                    # tudo (portais ativos)
python -m radar_pipeline materializar                            # só o BigQuery
```

Cidades: edite `radar_pipeline/config.py` (lista `CIDADES`).
Portais no `full`/Airflow: `export RADAR_PORTAIS_ATIVOS=olx,zapimoveis`.

## Como a coleta funciona

**OLX — modo listagem (rápido).** Cada página de resultados já traz ~50
anúncios estruturados (preço, preço anterior, bairro, área, quartos, fotos,
data de publicação). O runner lê esses dados direto, sem abrir anúncio por
anúncio, e bloqueia imagens/fontes no navegador. Só os anúncios **novos** são
abertos para buscar a descrição completa (`RADAR_MAX_DETALHES`, padrão 40;
`0` desliga). Anúncios já conhecidos herdam descrição do histórico.

**Qualidade.** Toda linha passa por `comum/validacao.py`:
- descartados (vão para `<prefixo>_quarentena_<ts>.csv` com o motivo):
  aluguel, sem preço, preço fora da faixa plausível;
- saneados (o anúncio segue, o campo vira vazio): área absurda ou que gera
  preço/m² impossível, contagens impossíveis, "preço anterior" ≤ preço atual.
- anúncios de outras cidades que a OLX mistura na página são descartados.
- cidade que não retornou dados não tem seus anúncios marcados como removidos.

Variáveis novas: `RADAR_MAX_DETALHES` (40), `RADAR_PAUSA_PAGINAS_S` (2),
`RADAR_MAX_PAGINAS_LISTAGEM` (50 páginas × 50 anúncios por cidade).

Testes: `../venv/bin/python -m pytest tests -q -p no:anyio`

## Portais novos (experimentais)

Zap, VivaReal, Imovelweb e Chaves na Mão têm adapters prontos, mas os padrões
de URL/link **precisam ser validados na sua máquina** (não dá para testar os
sites daqui). Roteiro:

1. `python -m radar_pipeline coletar --portal zapimoveis --tipo casas --cidades boituva`
2. Se vier vazio, abra a pasta `debug/` (HTML + screenshot da listagem) e
   ajuste `url_listagem`/`eh_link_anuncio` no adapter correspondente.
3. Validado, adicione o portal em `RADAR_PORTAIS_ATIVOS`.

Os IDs desses portais são prefixados (`zapimoveis-123...`) para não colidir com
os da OLX no `raw_olx_historico` (tabela compartilhada — a coluna `fonte`
diferencia a origem).

## Coleta diária na nuvem (produção)

Roda sozinha todo dia às **03:00 (Brasília)**, sem depender de nenhum PC:

```
Cloud Scheduler (radar-coleta-diaria, 0 3 * * *)
  → Cloud Run Job radar-coleta (Chromium headless, 2 vCPU / 4 GiB, até 5 h)
      → baixa o estado de gs://real-estate-raw-dev/estado/ (*_historico.csv)
      → para cada alvo de RADAR_TIPOS_ATIVOS: coletar → subir (BigQuery) → salva estado
      → rematerializa tb_oportunidades_web
```

- Alvos: `casas, terrenos, apartamentos, casas_aluguel, apartamentos_aluguel`.
- `RADAR_MAX_DETALHES=300` no job: até 300 anúncios por alvo têm a página aberta
  por dia (descrição, coordenadas, CEP); novos primeiro, depois os sem coordenadas.
- Um alvo com falha não derruba os outros; o job termina com erro e o log diz qual.
- Página que volta vazia é tentada de novo (3×). Cidade que volta com menos de
  60% do estoque anterior é tratada como incompleta: **nada é marcado como
  removido** (evita "vendas" falsas no termômetro).

Comandos úteis:

```bash
# atualizar o código do job (após mudar o pipeline)
gcloud run jobs deploy radar-coleta --source pipelines --region us-central1

# rodar agora (completo) ou só um alvo/cidade
gcloud scheduler jobs run radar-coleta-diaria --location us-central1
gcloud run jobs execute radar-coleta --region us-central1 \
  --args="python,-m,radar_pipeline,full,--tipo,casas_aluguel,--cidades,boituva"

# logs da última execução
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="radar-coleta"' --limit 100
```

⚠️ Com a coleta na nuvem ativa, **desligue a DAG local** (abaixo) para não
coletar duas vezes.

## Airflow (alternativa local)

```bash
source ~/radar-imobiliario-app/venv/bin/activate
pip install "apache-airflow==2.10.4" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.4/constraints-3.12.txt"

export AIRFLOW_HOME=~/airflow
airflow standalone          # primeira vez: cria config + usuário admin (senha no log)
```

Aponte a pasta de DAGs (uma vez):

```bash
mkdir -p ~/airflow/dags
ln -s ~/radar-imobiliario-app/pipelines/airflow/dags/radar_dag.py ~/airflow/dags/
```

UI em http://localhost:8080 → ative a DAG `radar_imobiliario`. Ela roda todo
dia às 03:00: coleta cada portal/tipo em sequência, sobe para o BigQuery e
rematerializa a `tb_oportunidades_web` (o app já reflete no próximo warmup).

Notas:
- O navegador abre janela (headless bloqueia mais). Com WSLg funciona dentro
  do Airflow local. Para tentar sem janela: `export RADAR_HEADLESS=true`.
- O Airflow precisa estar rodando (`airflow standalone`) para disparar no
  horário. Se o PC estiver desligado às 03:00, dispare manualmente pela UI.
- Variáveis úteis: `RADAR_MAX_PAGINAS` (10), `RADAR_MAX_ITENS` (200),
  `RADAR_PAUSA_S` (2), `ENABLE_PUBSUB` (true).

## Aviso

Coleta automatizada pode violar os termos de uso dos portais. Use volume
baixo, pausas entre requisições (já configuradas) e dados apenas para análise
própria.
