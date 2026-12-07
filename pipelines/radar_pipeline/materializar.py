"""Rematerializa a tb_oportunidades_web (mesmo SQL do agendamento no BigQuery)."""
from pathlib import Path

from google.cloud import bigquery

from . import config

SQL_PADRAO = f"""
CREATE OR REPLACE TABLE `{config.PROJECT_ID}.{config.DATASET_ID}.tb_oportunidades_web`
CLUSTER BY cidade, bairro
AS
SELECT * FROM `{config.PROJECT_ID}.{config.DATASET_ID}.vw_oportunidades_web`
"""


def materializar() -> None:
    sql_file = (
        Path(__file__).resolve().parent.parent.parent
        / "infra" / "bigquery" / "02_materializar_oportunidades.sql"
    )
    sql = sql_file.read_text(encoding="utf-8") if sql_file.exists() else SQL_PADRAO

    bq = bigquery.Client(project=config.PROJECT_ID)
    print("Rematerializando tb_oportunidades_web...")
    bq.query(sql).result()
    print("Materialização concluída.")
