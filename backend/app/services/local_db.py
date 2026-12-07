"""Modo local: mesmas consultas do BigQuery executadas em DuckDB sobre os CSVs.

Ativado com RADAR_FONTE_DADOS=local. Serve para desenvolver e testar o app
sem BigQuery (ou quando o BigQuery está indisponível).

Como funciona:
1. Carrega os `*_historico.csv` do pipeline em `raw_olx_historico`, com os
   mesmos tipos do BigQuery (upload.py → HISTORICO_SCHEMA).
2. Lê `infra/bigquery/01_vw_oportunidades_web.sql` — a definição oficial da
   lógica — e traduz para DuckDB com sqlglot. Materializa em
   `tb_oportunidades_web`.
3. Cada consulta do backend (escrita em SQL do BigQuery) é traduzida na hora.

Os CSVs são recarregados automaticamente quando mudam (ex.: coleta ou
backfill rodando em paralelo).
"""
import glob
import logging
import os
import re
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import sqlglot

from ..config import get_settings

logger = logging.getLogger(__name__)
_settings = get_settings()

RAIZ = Path(__file__).resolve().parents[3]
# Views oficiais, na ordem de criação (a de oportunidades usa a de liquidez)
SQL_VIEWS = [
    RAIZ / "infra" / "bigquery" / "00_vw_liquidez_bairros.sql",
    RAIZ / "infra" / "bigquery" / "01_vw_oportunidades_web.sql",
]

# Mesmos tipos do HISTORICO_SCHEMA em pipelines/radar_pipeline/upload.py
SCHEMA_RAW = {
    "id_imovel": "VARCHAR", "titulo": "VARCHAR", "descricao": "VARCHAR",
    "tipo_imovel": "VARCHAR", "finalidade": "VARCHAR", "preco_anunciado": "DOUBLE",
    "condominio": "DOUBLE", "iptu": "DOUBLE", "area_total_m2": "DOUBLE",
    "area_construida_m2": "DOUBLE", "quartos": "BIGINT", "banheiros": "BIGINT",
    "vagas_garagem": "BIGINT", "bairro": "VARCHAR", "cidade": "VARCHAR",
    "estado": "VARCHAR", "endereco_texto": "VARCHAR", "latitude": "DOUBLE",
    "longitude": "DOUBLE", "anunciante": "VARCHAR", "fonte": "VARCHAR",
    "url_anuncio": "VARCHAR", "imagem_principal_url": "VARCHAR",
    "imagens_urls": "VARCHAR", "qtd_imagens": "BIGINT", "data_coleta": "DATE",
    "ativo": "BOOLEAN", "preco_anterior": "DOUBLE", "data_publicacao": "DATE",
    "data_primeira_captura": "DATE", "data_ultima_captura": "DATE",
    "data_ultima_execucao": "TIMESTAMP",
}

_lock = threading.RLock()
_con: duckdb.DuckDBPyConnection | None = None
_assinatura: tuple | None = None


def _arquivos() -> list[str]:
    return sorted(glob.glob(_settings.dados_locais_glob))


def _assinatura_atual(arquivos: list[str]) -> tuple:
    # o SQL da view entra na assinatura: editar a lógica recarrega na hora
    return tuple((f, os.path.getmtime(f)) for f in [*arquivos, *map(str, SQL_VIEWS)])


def _bq_para_duckdb(sql: str) -> str:
    # Referências `projeto.dataset.tabela` viram só `tabela` no DuckDB.
    sql = re.sub(r"`[\w-]+\.[\w-]+\.(\w+)`", r"`\1`", sql)
    return ";\n".join(sqlglot.transpile(sql, read="bigquery", write="duckdb"))


@lru_cache(maxsize=512)
def _traduzir(sql: str) -> str:
    return _bq_para_duckdb(sql)


def _carregar(arquivos: list[str]) -> duckdb.DuckDBPyConnection:
    if not arquivos:
        raise FileNotFoundError(
            f"Nenhum CSV em {_settings.dados_locais_glob}. Rode a coleta do pipeline primeiro."
        )
    con = duckdb.connect(":memory:")

    # Lê tudo como texto e converte com TRY_CAST: CSVs antigos têm colunas a
    # menos e valores sujos; nada disso pode derrubar o app.
    partes = []
    for arq in arquivos:
        colunas = con.execute(
            "SELECT * FROM read_csv(?, all_varchar=true, header=true) LIMIT 0", [arq]
        ).description
        existentes = {c[0] for c in colunas}
        selects = []
        for nome, tipo in SCHEMA_RAW.items():
            if nome not in existentes:
                selects.append(f"CAST(NULL AS {tipo}) AS {nome}")
            elif tipo == "VARCHAR":
                selects.append(f"NULLIF({nome}, '') AS {nome}")
            elif tipo == "BOOLEAN":
                selects.append(f"TRY_CAST(lower({nome}) IN ('true', '1') AS BOOLEAN) AS {nome}")
            else:
                selects.append(f"TRY_CAST(NULLIF({nome}, '') AS {tipo}) AS {nome}")
        caminho = arq.replace("'", "''")
        partes.append(
            f"SELECT {', '.join(selects)} FROM read_csv('{caminho}', all_varchar=true, header=true)"
        )
    con.execute("CREATE TABLE raw_olx_historico AS " + " UNION ALL ".join(partes))
    # registro de cargas (no BigQuery é a stage em append); local: vazio
    con.execute(
        "CREATE TABLE raw_olx_stage AS SELECT finalidade, cidade, tipo_imovel, data_coleta "
        "FROM raw_olx_historico WHERE FALSE"
    )

    for sql_view in SQL_VIEWS:
        con.execute(_bq_para_duckdb(sql_view.read_text(encoding="utf-8")))
    con.execute("CREATE TABLE tb_oportunidades_web AS SELECT * FROM vw_oportunidades_web")

    n_raw = con.execute("SELECT COUNT(*) FROM raw_olx_historico").fetchone()[0]
    n_op = con.execute("SELECT COUNT(*) FROM tb_oportunidades_web").fetchone()[0]
    logger.info("Modo local: %d anúncios brutos → %d na tabela de oportunidades (%d CSVs)",
                n_raw, n_op, len(arquivos))
    return con


def _conexao() -> duckdb.DuckDBPyConnection:
    global _con, _assinatura
    with _lock:
        arquivos = _arquivos()
        assinatura = _assinatura_atual(arquivos)
        if _con is None or assinatura != _assinatura:
            if _con is not None:
                logger.info("Modo local: CSVs ou SQL da view mudaram, recarregando.")
                # dados novos: o cache de consultas do backend precisa ser limpo
                from . import bigquery as bq

                bq.limpar_cache()
            novo = _carregar(arquivos)
            if _con is not None:
                _con.close()
            _con, _assinatura = novo, assinatura
        return _con


def garantir_atualizado() -> None:
    """Recarrega os dados se algum CSV ou o SQL da view mudou."""
    _conexao()


def _valor_param(p) -> Any:
    return list(p.values) if hasattr(p, "values") else p.value


def run(sql: str, params: list) -> list[dict]:
    """Executa SQL do BigQuery (com parâmetros do client BigQuery) no DuckDB."""
    traduzido = _traduzir(sql)
    valores = {p.name: _valor_param(p) for p in params}
    # DuckDB reclama de parâmetros não usados na consulta
    usados = {k: v for k, v in valores.items() if f"${k}" in traduzido}
    with _lock:
        cur = _conexao().cursor()
        try:
            res = cur.execute(traduzido, usados)
            colunas = [d[0] for d in res.description]
            return [dict(zip(colunas, linha)) for linha in res.fetchall()]
        finally:
            cur.close()
