"""Modo local: a view oficial (SQL do BigQuery) precisa rodar no DuckDB.

Se alguém usar no 00_vw_oportunidades_web.sql uma função que o sqlglot não
traduz, este teste quebra antes de o modo local quebrar.
"""
import csv

import pytest

pytest.importorskip("duckdb")
pytest.importorskip("sqlglot")

CAMPOS = [
    "id_imovel", "titulo", "descricao", "tipo_imovel", "finalidade", "preco_anunciado",
    "area_total_m2", "quartos", "banheiros", "vagas_garagem", "bairro", "cidade", "estado",
    "url_anuncio", "imagem_principal_url", "qtd_imagens", "data_coleta", "ativo",
    "preco_anterior", "data_publicacao", "data_primeira_captura", "data_ultima_captura",
]


def _linha(i, preco, area=100, bairro="Centro", ativo="True", anterior=""):
    return {
        "id_imovel": str(i), "titulo": f"Casa {i}", "descricao": "", "tipo_imovel": "casa",
        "finalidade": "venda", "preco_anunciado": preco, "area_total_m2": area, "quartos": i % 4,
        "banheiros": 1, "vagas_garagem": 1, "bairro": bairro, "cidade": "Boituva", "estado": "SP",
        "url_anuncio": f"https://x/{i}", "imagem_principal_url": "https://img/x.jpg", "qtd_imagens": 8,
        "data_coleta": "2026-12-01", "ativo": ativo, "preco_anterior": anterior,
        "data_publicacao": "2026-10-01", "data_primeira_captura": "2026-10-01",
        "data_ultima_captura": "2026-12-01",
    }


@pytest.fixture
def db(tmp_path, monkeypatch):
    linhas = [_linha(i, 500_000) for i in range(1, 10)]          # mediana 5.000/m²
    linhas.append(_linha(50, 300_000, anterior=400_000))          # 40% abaixo + queda
    linhas.append(_linha(51, 900_000, ativo="False"))             # inativo: fora
    linhas.append(_linha(52, 100_000, area=1.2))                  # área corrompida: fora
    arq = tmp_path / "imoveis_olx_casas_historico.csv"
    with open(arq, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)

    from app.config import get_settings
    from app.services import local_db

    monkeypatch.setattr(get_settings(), "dados_locais_glob", str(arq))
    monkeypatch.setattr(local_db, "_con", None)
    monkeypatch.setattr(local_db, "_assinatura", None)
    return local_db._conexao()


def test_view_oficial_roda_no_duckdb(db):
    ids = {r[0] for r in db.execute("SELECT id_imovel FROM tb_oportunidades_web").fetchall()}
    assert "51" not in ids and "52" not in ids
    assert len(ids) == 10


def test_oportunidade_classificada(db):
    r = db.execute(
        "SELECT percentual_abaixo_mediana, percentual_queda_preco, criterio_comparacao, "
        "classificacao_final_radar, motivo_final_radar FROM tb_oportunidades_web WHERE id_imovel = '50'"
    ).fetchone()
    assert r[0] == 40.0
    assert r[1] == 25.0
    assert r[2] == "bairro"
    assert r[3] == "Oportunidade forte"
    assert "40.0% abaixo da mediana do bairro" in r[4]


def test_consultas_do_backend_no_modo_local(db, monkeypatch):
    from app.config import get_settings
    from app.schemas import Filtros
    from app.services import bigquery as bq

    monkeypatch.setattr(get_settings(), "fonte_dados", "local")
    bq.limpar_cache()
    rows, total = bq.listar_imoveis(Filtros(cidades=["Boituva"]), page=1, page_size=5, ordenar="score")
    assert total == 10 and rows[0]["id_imovel"] == "50"
    assert bq.obter_stats(Filtros())["kpis"]["total_imoveis"] == 10
    assert "Oportunidade forte" in bq.obter_facets()["classificacoes"]


def test_detalhe_com_composicao_e_comparaveis(db, monkeypatch):
    from app.config import get_settings
    from app.services import bigquery as bq

    monkeypatch.setattr(get_settings(), "fonte_dados", "local")
    bq.limpar_cache()
    d = bq.obter_imovel("50")
    assert d["imagens"] == ["https://img/x.jpg"]
    assert d["composicao_score"]["preco"] == 45.0
    assert len(d["comparaveis"]) == 6 and all(c["id_imovel"] != "50" for c in d["comparaveis"])
    assert bq.obter_imovel("nao-existe") is None
