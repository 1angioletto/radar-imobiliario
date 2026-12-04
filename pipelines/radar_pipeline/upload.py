"""Carga dos CSVs de qualquer portal para o BigQuery.

Fluxo (mesmo desenho do upload legado, agora parametrizado por portal/tipo):
CSV local → GCS → stage compartilhada → MERGE no histórico raw_olx_historico.

Nota: o nome `raw_olx_historico` é legado — hoje a tabela recebe TODOS os
portais (a coluna `fonte` diferencia). A view vw_oportunidades_web lê dela,
então novos portais entram no radar automaticamente.
"""
import csv
import re
import tempfile
from pathlib import Path
from typing import Optional

from google.api_core.exceptions import NotFound
from google.cloud import bigquery, storage

from . import config
from .portais import obter_portal

STAGE_TABLE = "raw_olx_stage"
HISTORICO_TABLE = "raw_olx_historico"
NOVOS_TABLE = "raw_olx_novos"
ATUALIZADOS_TABLE = "raw_olx_atualizados"
REMOVIDOS_TABLE = "raw_olx_removidos"

BASE_SCHEMA = [
    bigquery.SchemaField("id_imovel", "STRING"),
    bigquery.SchemaField("titulo", "STRING"),
    bigquery.SchemaField("descricao", "STRING"),
    bigquery.SchemaField("tipo_imovel", "STRING"),
    bigquery.SchemaField("finalidade", "STRING"),
    bigquery.SchemaField("preco_anunciado", "FLOAT"),
    bigquery.SchemaField("condominio", "FLOAT"),
    bigquery.SchemaField("iptu", "FLOAT"),
    bigquery.SchemaField("area_total_m2", "FLOAT"),
    bigquery.SchemaField("area_construida_m2", "FLOAT"),
    bigquery.SchemaField("quartos", "INT64"),
    bigquery.SchemaField("banheiros", "INT64"),
    bigquery.SchemaField("vagas_garagem", "INT64"),
    bigquery.SchemaField("bairro", "STRING"),
    bigquery.SchemaField("cidade", "STRING"),
    bigquery.SchemaField("estado", "STRING"),
    bigquery.SchemaField("endereco_texto", "STRING"),
    bigquery.SchemaField("latitude", "FLOAT"),
    bigquery.SchemaField("longitude", "FLOAT"),
    bigquery.SchemaField("anunciante", "STRING"),
    bigquery.SchemaField("fonte", "STRING"),
    bigquery.SchemaField("url_anuncio", "STRING"),
    bigquery.SchemaField("imagem_principal_url", "STRING"),
    bigquery.SchemaField("imagens_urls", "STRING"),
    bigquery.SchemaField("qtd_imagens", "INT64"),
    bigquery.SchemaField("data_coleta", "DATE"),
    bigquery.SchemaField("ativo", "BOOL"),
    # Novos (coleta pela listagem). _ensure_table adiciona nas tabelas existentes.
    bigquery.SchemaField("preco_anterior", "FLOAT"),
    bigquery.SchemaField("data_publicacao", "DATE"),
]

HISTORICO_SCHEMA = BASE_SCHEMA + [
    bigquery.SchemaField("data_primeira_captura", "DATE"),
    bigquery.SchemaField("data_ultima_captura", "DATE"),
    bigquery.SchemaField("data_ultima_execucao", "DATETIME"),
]

EVENT_SCHEMA = BASE_SCHEMA + [
    bigquery.SchemaField("tipo_evento", "STRING"),
    bigquery.SchemaField("data_execucao", "DATETIME"),
]

UPDATED_EVENT_SCHEMA = EVENT_SCHEMA + [
    bigquery.SchemaField("campos_alterados", "STRING"),
]

_COLUNAS = [f.name for f in BASE_SCHEMA]


def _ensure_table(bq: bigquery.Client, table_name: str, schema) -> list:
    """Cria a tabela ou adiciona colunas faltantes. Retorna o schema final."""
    ref = f"{config.PROJECT_ID}.{config.DATASET_ID}.{table_name}"
    try:
        table = bq.get_table(ref)
        existing = {f.name for f in table.schema}
        missing = [f for f in schema if f.name not in existing]
        if missing:
            table.schema = list(table.schema) + missing
            table = bq.update_table(table, ["schema"])
            print(f"Colunas adicionadas em {table_name}: {[f.name for f in missing]}")
        return list(table.schema)
    except NotFound:
        bq.create_table(bigquery.Table(ref, schema=schema))
        print(f"Tabela criada: {ref}")
        return list(schema)


def _alinhar_csv(local: Path, schema) -> Path:
    """Reescreve o CSV na ordem exata de colunas da tabela de destino.

    O load de CSV é posicional. Quando colunas novas são adicionadas ao fim de
    uma tabela que já tinha colunas extras (ex.: tipo_evento), a ordem do CSV
    deixaria de bater — aqui ela é sempre derivada do schema real.
    """
    nomes = [f.name for f in schema]
    destino = Path(tempfile.mkdtemp(prefix="radar_upload_")) / local.name
    with open(local, encoding="utf-8", newline="") as fin, open(
        destino, "w", encoding="utf-8", newline=""
    ) as fout:
        writer = csv.DictWriter(fout, fieldnames=nomes, restval="", extrasaction="ignore")
        writer.writeheader()
        tipos = {f.name: f.field_type for f in schema}
        for row in csv.DictReader(fin):
            for nome, tipo in tipos.items():
                if tipo in ("DATE", "DATETIME", "TIMESTAMP") and row.get(nome):
                    row[nome] = _normalizar_data(row[nome], tipo)
            writer.writerow(row)
    return destino


_RE_DATA = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}):?(\d{2}):?(\d{2}))?")


def _normalizar_data(valor: str, tipo: str) -> str:
    """'2026-12-03 175037' → '2026-12-03 17:50:37'; irrecuperável → vazio.

    Uma única data malformada faria o BigQuery rejeitar o arquivo inteiro
    (max_bad_records=0).
    """
    m = _RE_DATA.match(valor.strip())
    if not m:
        return ""
    data, h, mi, se = m.groups()
    if tipo == "DATE":
        return data
    return f"{data} {h or '00'}:{mi or '00'}:{se or '00'}"


def _latest(pattern: str) -> Optional[Path]:
    files = sorted(Path(config.OUTPUT_DIR).glob(pattern))
    return files[-1] if files else None


def _to_gcs(st: storage.Client, local: Path, prefix: str) -> str:
    blob = st.bucket(config.BUCKET_NAME).blob(f"{prefix}/{local.name}")
    blob.upload_from_filename(str(local))
    uri = f"gs://{config.BUCKET_NAME}/{prefix}/{local.name}"
    print(f"GCS: {uri}")
    return uri


def _load(bq: bigquery.Client, uri: str, table: str, schema, disposition) -> None:
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=False,
        schema=schema,
        write_disposition=disposition,
        allow_quoted_newlines=True,
        max_bad_records=0,
    )
    ref = f"{config.PROJECT_ID}.{config.DATASET_ID}.{table}"
    bq.load_table_from_uri(uri, ref, job_config=job_config).result()
    print(f"Carga: {ref}")


def _merge_historico(bq: bigquery.Client, stage_scope: str) -> None:
    """MERGE da stage do escopo atual para o histórico compartilhado."""
    # "ativo" fica fora: é definido explicitamente como TRUE logo abaixo
    set_cols = ",\n        ".join(
        f"T.{c} = S.{c}" for c in _COLUNAS if c not in ("id_imovel", "ativo")
    )
    insert_cols = ", ".join(_COLUNAS)
    values_cols = ", ".join(f"S.{c}" for c in _COLUNAS)

    query = f"""
    MERGE `{config.PROJECT_ID}.{config.DATASET_ID}.{HISTORICO_TABLE}` T
    USING (
      SELECT * EXCEPT(rn) FROM (
        SELECT *, ROW_NUMBER() OVER (
          PARTITION BY id_imovel ORDER BY data_coleta DESC
        ) AS rn
        FROM `{config.PROJECT_ID}.{config.DATASET_ID}.{stage_scope}`
        WHERE id_imovel IS NOT NULL
      ) WHERE rn = 1
    ) S
    ON T.id_imovel = S.id_imovel
    WHEN MATCHED THEN UPDATE SET
        {set_cols},
        T.ativo = TRUE,
        T.data_ultima_captura = S.data_coleta,
        T.data_ultima_execucao = CURRENT_DATETIME()
    WHEN NOT MATCHED THEN INSERT (
        {insert_cols}, data_primeira_captura, data_ultima_captura, data_ultima_execucao
    ) VALUES (
        {values_cols}, S.data_coleta, S.data_coleta, CURRENT_DATETIME()
    )
    """
    bq.query(query).result()
    print(f"MERGE concluído: {stage_scope} → {HISTORICO_TABLE}")


def _marcar_removidos(bq: bigquery.Client, stage_removidos: str) -> None:
    """Marca como inativos os anúncios que o coletor listou como removidos.

    Usa o arquivo de removidos do runner (não "tudo que não veio nesta carga"):
    o runner já descarta remoções de cidades com coleta incompleta, então uma
    página que falhou não vira "venda" falsa no termômetro.
    """
    t = f"`{config.PROJECT_ID}.{config.DATASET_ID}.{HISTORICO_TABLE}`"
    r = f"`{config.PROJECT_ID}.{config.DATASET_ID}.{stage_removidos}`"
    job = bq.query(f"""
    UPDATE {t} T
    SET ativo = FALSE, data_ultima_execucao = CURRENT_DATETIME()
    WHERE T.ativo AND T.id_imovel IN (SELECT id_imovel FROM {r} WHERE id_imovel IS NOT NULL)
    """)
    job.result()
    print(f"Removidos marcados como inativos: {job.num_dml_affected_rows or 0}")


def subir_historico(portal_nome: str, tipo: str) -> None:
    """Carga única do histórico local (ativos + inativos + datas de captura).

    Usado para levar ao BigQuery o passado já coletado — necessário para as
    métricas de liquidez (tempo até sair, idade do estoque). O histórico local
    é a fonte da verdade de `ativo` e das datas de captura.
    """
    portal = obter_portal(portal_nome)
    prefixo = portal.prefixo_arquivo(tipo)
    arquivo = Path(config.OUTPUT_DIR) / f"{prefixo}_historico.csv"
    if not arquivo.exists():
        print(f"Sem histórico em {arquivo}.")
        return

    st = storage.Client(project=config.PROJECT_ID)
    bq = bigquery.Client(project=config.PROJECT_ID)
    stage = f"raw_{portal.nome}_{tipo}_hist_stage"
    _ensure_table(bq, HISTORICO_TABLE, HISTORICO_SCHEMA)
    uri = _to_gcs(st, _alinhar_csv(arquivo, HISTORICO_SCHEMA), f"{portal.nome}/{tipo}/historico")
    _load(bq, uri, stage, HISTORICO_SCHEMA, bigquery.WriteDisposition.WRITE_TRUNCATE)

    cols = [f.name for f in HISTORICO_SCHEMA]
    base = [c for c in _COLUNAS if c not in ("id_imovel", "ativo")]
    set_cols = ",\n        ".join(f"T.{c} = IFNULL(S.{c}, T.{c})" for c in base)
    bq.query(f"""
    MERGE `{config.PROJECT_ID}.{config.DATASET_ID}.{HISTORICO_TABLE}` T
    USING (
      SELECT * FROM `{config.PROJECT_ID}.{config.DATASET_ID}.{stage}`
      WHERE id_imovel IS NOT NULL
      QUALIFY ROW_NUMBER() OVER (PARTITION BY id_imovel ORDER BY data_ultima_captura DESC) = 1
    ) S
    ON T.id_imovel = S.id_imovel
    WHEN MATCHED THEN UPDATE SET
        {set_cols},
        T.ativo = S.ativo,
        T.data_primeira_captura = LEAST(IFNULL(T.data_primeira_captura, S.data_primeira_captura),
                                        IFNULL(S.data_primeira_captura, T.data_primeira_captura)),
        T.data_ultima_captura = GREATEST(IFNULL(T.data_ultima_captura, S.data_ultima_captura),
                                         IFNULL(S.data_ultima_captura, T.data_ultima_captura)),
        T.data_ultima_execucao = IFNULL(S.data_ultima_execucao, T.data_ultima_execucao)
    WHEN NOT MATCHED THEN INSERT ({", ".join(cols)})
    VALUES ({", ".join(f"S.{c}" for c in cols)})
    """).result()
    print(f"Histórico carregado: {arquivo.name} → {HISTORICO_TABLE}")


def subir(portal_nome: str, tipo: str) -> None:
    portal = obter_portal(portal_nome)
    prefixo = portal.prefixo_arquivo(tipo)
    gcs_prefix = f"{portal.nome}/{tipo}"

    st = storage.Client(project=config.PROJECT_ID)
    bq = bigquery.Client(project=config.PROJECT_ID)

    stage_scope = f"raw_{portal.nome}_{tipo}_stage"

    schemas = {
        STAGE_TABLE: _ensure_table(bq, STAGE_TABLE, BASE_SCHEMA),
        stage_scope: _ensure_table(bq, stage_scope, BASE_SCHEMA),
        NOVOS_TABLE: _ensure_table(bq, NOVOS_TABLE, EVENT_SCHEMA),
        ATUALIZADOS_TABLE: _ensure_table(bq, ATUALIZADOS_TABLE, UPDATED_EVENT_SCHEMA),
        REMOVIDOS_TABLE: _ensure_table(bq, REMOVIDOS_TABLE, EVENT_SCHEMA),
    }
    _ensure_table(bq, HISTORICO_TABLE, HISTORICO_SCHEMA)

    full_file = _latest(f"{prefixo}_full_*.csv")
    if not full_file:
        print(f"Nenhum arquivo {prefixo}_full_*.csv em {config.OUTPUT_DIR}.")
        return

    print(f"Full selecionado: {full_file.name}")

    # Stage do escopo é truncada a cada carga (só a execução mais recente);
    # a stage compartilhada acumula por compatibilidade com o fluxo legado.
    full_uri = _to_gcs(st, _alinhar_csv(full_file, BASE_SCHEMA), f"{gcs_prefix}/full")
    _load(bq, full_uri, stage_scope, BASE_SCHEMA, bigquery.WriteDisposition.WRITE_TRUNCATE)
    full_uri_stage = _to_gcs(
        st, _alinhar_csv(full_file, schemas[STAGE_TABLE]), f"{gcs_prefix}/full_stage"
    )
    _load(bq, full_uri_stage, STAGE_TABLE, schemas[STAGE_TABLE], bigquery.WriteDisposition.WRITE_APPEND)
    _merge_historico(bq, stage_scope)

    eventos = [
        (f"{prefixo}_novos_*.csv", NOVOS_TABLE, EVENT_SCHEMA, "eventos/novos"),
        (f"{prefixo}_atualizados_*.csv", ATUALIZADOS_TABLE, UPDATED_EVENT_SCHEMA, "eventos/atualizados"),
        (f"{prefixo}_removidos_*.csv", REMOVIDOS_TABLE, EVENT_SCHEMA, "eventos/removidos"),
    ]
    for pattern, table, _schema, pasta in eventos:
        arquivo = _latest(pattern)
        if arquivo and arquivo.stat().st_mtime >= full_file.stat().st_mtime - 300:
            uri = _to_gcs(st, _alinhar_csv(arquivo, schemas[table]), f"{gcs_prefix}/{pasta}")
            _load(bq, uri, table, schemas[table], bigquery.WriteDisposition.WRITE_APPEND)
            if table == REMOVIDOS_TABLE:
                stage_removidos = f"raw_{portal.nome}_{tipo}_removidos_stage"
                uri_r = _to_gcs(st, _alinhar_csv(arquivo, EVENT_SCHEMA), f"{gcs_prefix}/{pasta}_stage")
                _load(bq, uri_r, stage_removidos, EVENT_SCHEMA, bigquery.WriteDisposition.WRITE_TRUNCATE)
                _marcar_removidos(bq, stage_removidos)

    print("Upload finalizado com sucesso.")
