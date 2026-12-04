"""DAG do Radar Imobiliário: coleta → upload → materialização.

Roda diariamente às 03:00. As tasks são sequenciais de propósito: cada coleta
abre um navegador Chromium, e duas janelas simultâneas dobram a chance de
bloqueio pelos portais.

Portais executados: variável de ambiente RADAR_PORTAIS_ATIVOS
(ex.: "olx" ou "olx,zapimoveis,vivareal"). Default: só OLX.
"""
import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJETO_DIR = os.getenv("RADAR_PROJETO_DIR", "/home/gui_adm/radar-imobiliario-app")
VENV = f"{PROJETO_DIR}/venv/bin/activate"
PIPELINES_DIR = f"{PROJETO_DIR}/pipelines"

PORTAIS = [
    p.strip()
    for p in os.getenv("RADAR_PORTAIS_ATIVOS", "olx").split(",")
    if p.strip()
]
TIPOS = [
    t.strip()
    for t in os.getenv("RADAR_TIPOS_ATIVOS", "casas,terrenos").split(",")
    if t.strip()
]


def _cmd(subcomando: str) -> str:
    return f"source {VENV} && cd {PIPELINES_DIR} && python -m radar_pipeline {subcomando}"


with DAG(
    dag_id="radar_imobiliario",
    description="Coleta OLX e portais, sobe para o BigQuery e rematerializa o app",
    start_date=datetime(2026, 1, 1),
    schedule="0 3 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "radar",
        "retries": 1,
        "retry_delay": timedelta(minutes=10),
    },
    tags=["radar", "scraping", "bigquery"],
) as dag:
    anterior = None

    for portal in PORTAIS:
        for tipo in TIPOS:
            coleta = BashOperator(
                task_id=f"coletar_{portal}_{tipo}",
                bash_command=_cmd(f"coletar --portal {portal} --tipo {tipo}"),
                execution_timeout=timedelta(hours=3),
            )
            upload = BashOperator(
                task_id=f"subir_{portal}_{tipo}",
                bash_command=_cmd(f"subir --portal {portal} --tipo {tipo}"),
                execution_timeout=timedelta(minutes=30),
            )
            coleta >> upload
            if anterior is not None:
                anterior >> coleta
            anterior = upload

    materializar = BashOperator(
        task_id="materializar_oportunidades",
        bash_command=_cmd("materializar"),
        execution_timeout=timedelta(minutes=15),
        # roda mesmo se alguma coleta falhar: aproveita o que subiu
        trigger_rule="all_done",
    )

    if anterior is not None:
        anterior >> materializar
