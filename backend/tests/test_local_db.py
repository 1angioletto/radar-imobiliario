"""Modo local: a view oficial (SQL do BigQuery) precisa rodar no DuckDB.

Se alguém usar no 01_vw_oportunidades_web.sql uma função que o sqlglot não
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


def _linha(i, preco, area=100, bairro="Centro", ativo="True", anterior="", finalidade="venda"):
    return {
        "id_imovel": str(i), "titulo": f"Casa {i}", "descricao": "", "tipo_imovel": "casa",
        "finalidade": finalidade, "preco_anunciado": preco, "area_total_m2": area, "quartos": i % 4,
        # banheiros = i: cada linha é um imóvel distinto (não agrupa)
        "banheiros": i, "vagas_garagem": 1, "bairro": bairro, "cidade": "Boituva", "estado": "SP",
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
    linhas.append(_linha(53, 500_000, area=1_500))               # área de terreno: 93% "abaixo"
    # aluguel: 5 casas a R$ 20/m²/mês (mediana) + 1 barata a R$ 15/m²
    linhas += [_linha(100 + i, 2_000, finalidade="aluguel") for i in range(5)]
    linhas.append(_linha(110, 1_500, finalidade="aluguel"))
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
    assert len(ids) == 17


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
    assert total == 11 and rows[0]["id_imovel"] in {"50", "53"}
    assert bq.obter_stats(Filtros())["kpis"]["total_imoveis"] == 11
    assert bq.obter_stats(Filtros(modulo="aluguel"))["kpis"]["total_imoveis"] == 6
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


def test_aluguel_comparado_so_com_aluguel_e_rentabilidade(db, monkeypatch):
    from app.config import get_settings
    from app.schemas import Filtros
    from app.services import bigquery as bq

    r = db.execute(
        "SELECT finalidade, mediana_preco_m2_regiao, percentual_abaixo_mediana, classificacao_final_radar "
        "FROM tb_oportunidades_web WHERE id_imovel = '110'"
    ).fetchone()
    assert r[0] == "aluguel" and r[1] == 20.0 and r[2] == 25.0      # vs. aluguel, não vs. venda
    assert r[3] != "Sem oportunidade"

    # venda: aluguel estimado = 100 m² × R$ 20 = R$ 2.000/mês → 2.000×12/500.000 = 4,8% a.a.
    v = db.execute(
        "SELECT aluguel_estimado, rentabilidade_bruta_pct FROM tb_oportunidades_web WHERE id_imovel = '1'"
    ).fetchone()
    assert v == (2000.0, 4.8)

    # preço/m² > 60% abaixo da região (área de terreno): rentabilidade não estimada
    s = db.execute(
        "SELECT rentabilidade_bruta_pct, aluguel_estimado, rentabilidade_regiao_pct "
        "FROM tb_oportunidades_web WHERE id_imovel = '53'"
    ).fetchone()
    assert s[0] is None and s[1] is None and s[2] == 4.8

    monkeypatch.setattr(get_settings(), "fonte_dados", "local")
    bq.limpar_cache()
    rows, total = bq.listar_imoveis(Filtros(modulo="aluguel"), page=1, page_size=10, ordenar="desconto")
    assert total == 6 and rows[0]["id_imovel"] == "110" and rows[0]["finalidade"] == "aluguel"
    assert bq.obter_facets("aluguel")["cidades"] == ["Boituva"]


def test_termometro_de_bairros(db, monkeypatch):
    from app.config import get_settings
    from app.schemas import Filtros
    from app.services import bigquery as bq

    linhas = db.execute(
        "SELECT nivel, bairro, estoque_ativo, idade_mediana_estoque, metodo, termometro "
        "FROM vw_liquidez_bairros WHERE finalidade = 'venda' AND tipo_imovel = 'casa' ORDER BY nivel"
    ).fetchall()
    bairro = next(l for l in linhas if l[0] == "bairro")
    cidade = next(l for l in linhas if l[0] == "cidade")
    assert bairro[1] == "Centro" and cidade[1] is None
    assert bairro[4] == "idade do estoque"          # 1 coleta só: sem giro
    assert bairro[5] in {"Quente", "Morno", "Frio"}
    # inativo (id 51) não entra no estoque; área corrompida (52) entra:
    # sai das oportunidades, mas é um anúncio real no ar
    assert bairro[2] == 12

    # o score das oportunidades usa o termômetro
    liq = db.execute("SELECT DISTINCT liquidez_bairro FROM tb_oportunidades_web WHERE finalidade='venda'").fetchall()
    assert {l[0] for l in liq} <= {"Quente", "Morno", "Frio", "Sem amostra"}

    monkeypatch.setattr(get_settings(), "fonte_dados", "local")
    bq.limpar_cache()
    rows = bq.liquidez_bairros(Filtros(cidades=["Boituva"]))
    assert {r["nivel"] for r in rows} == {"bairro", "cidade"}


def test_estoque_da_estreia_de_um_portal_tem_idade_desconhecida(tmp_path, monkeypatch):
    """VivaReal não informa a data de publicação na listagem: o que já estava no
    ar na 1ª coleta não pode parecer publicado nesse dia (bairro "Quente" falso)."""
    def vr(i, primeira):
        return {**_linha(1000 + i, 500_000), "id_imovel": f"vivareal-{i}", "fonte": "vivareal_playwright",
                "data_publicacao": "", "data_primeira_captura": primeira}

    linhas = [{**_linha(i, 500_000), "fonte": "olx_playwright"} for i in range(1, 6)]
    linhas += [vr(1, "2026-11-20"), vr(2, "2026-11-20"), vr(3, "2026-11-30")]  # estreia 20/11 (+7 dias de tolerância)
    arq = tmp_path / "imoveis_mix_historico.csv"
    with open(arq, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS + ["fonte"])
        w.writeheader()
        w.writerows(linhas)

    from app.config import get_settings
    from app.services import local_db

    monkeypatch.setattr(get_settings(), "dados_locais_glob", str(arq))
    monkeypatch.setattr(local_db, "_con", None)
    monkeypatch.setattr(local_db, "_assinatura", None)
    db = local_db._conexao()
    r = dict(db.execute(
        "SELECT id_imovel, dias_anunciado FROM tb_oportunidades_web WHERE id_imovel LIKE 'vivareal-%'"
    ).fetchall())
    assert r["vivareal-1"] is None and r["vivareal-2"] is None  # no ar na estreia
    assert r["vivareal-3"] is not None                          # entrou depois: data conhecida
    scores = db.execute("SELECT COUNT(*) FROM tb_oportunidades_web WHERE score_final_radar IS NULL").fetchone()[0]
    assert scores == 0
    olx = db.execute("SELECT MIN(dias_anunciado) FROM tb_oportunidades_web WHERE id_imovel NOT LIKE 'v%'").fetchone()[0]
    assert olx is not None


def _db_com(tmp_path, monkeypatch, linhas, extras):
    arq = tmp_path / "imoveis_mix_historico.csv"
    with open(arq, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS + extras)
        w.writeheader()
        w.writerows(linhas)

    from app.config import get_settings
    from app.services import local_db

    monkeypatch.setattr(get_settings(), "dados_locais_glob", str(arq))
    monkeypatch.setattr(local_db, "_con", None)
    monkeypatch.setattr(local_db, "_assinatura", None)
    return local_db._conexao()


def test_mesmo_imovel_em_dois_portais_vira_um_anuncio(tmp_path, monkeypatch):
    """OLX e VivaReal (ou 2 corretores) anunciando o mesmo imóvel: uma linha só,
    com o anúncio mais completo e o que faltar vindo do grupo."""
    extras = ["fonte", "latitude", "longitude"]
    linhas = [{**_linha(i, 500_000), "fonte": "olx_playwright"} for i in range(1, 6)]
    olx = {**_linha(7, 400_000), "fonte": "olx_playwright", "anterior": "",
           "preco_anterior": 450_000, "data_publicacao": "2026-09-01"}
    vr = {**_linha(7, 400_000), "id_imovel": "vivareal-7", "fonte": "vivareal_playwright",
          "url_anuncio": "https://vr/7", "data_publicacao": "", "latitude": -23.3, "longitude": -47.6}
    vr2 = {**vr, "id_imovel": "vivareal-8", "url_anuncio": "https://vr/8"}   # outro corretor
    outro_preco = {**vr, "id_imovel": "vivareal-9", "preco_anunciado": 410_000}  # preço diferente
    linhas += [olx, vr, vr2, outro_preco]
    db = _db_com(tmp_path, monkeypatch, [{k: v for k, v in l.items() if k != "anterior"} for l in linhas], extras)

    r = db.execute(
        "SELECT id_imovel, qtd_anuncios_agrupados, portais, urls_anuncios, latitude, longitude, "
        "preco_anterior, possivel_duplicado FROM tb_oportunidades_web "
        "WHERE id_imovel IN ('7', 'vivareal-7', 'vivareal-8', 'vivareal-9') ORDER BY id_imovel"
    ).fetchall()
    assert [l[0] for l in r] == ["7", "vivareal-9"]        # o da OLX (tem data) representa o grupo
    grupo = r[0]
    assert grupo[1] == 3 and grupo[2] == "OLX, VivaReal"
    assert grupo[3].split(" ")[0] == "https://x/7" and "https://vr/8" in grupo[3]
    assert (grupo[4], grupo[5]) == (-23.3, -47.6)          # coordenadas do VivaReal
    assert grupo[6] == 450_000
    assert grupo[7] is True                                 # há similar a outro preço (vivareal-9)

    # termômetro: o grupo conta 1 no estoque (5 + grupo + vivareal-9 = 7)
    estoque = db.execute(
        "SELECT estoque_ativo FROM vw_liquidez_bairros WHERE nivel = 'bairro' AND finalidade = 'venda'"
    ).fetchone()[0]
    assert estoque == 7


def test_sem_bairro_nao_agrupa(tmp_path, monkeypatch):
    a = {**_linha(1, 500_000), "bairro": "", "fonte": "olx_playwright"}
    b = {**a, "id_imovel": "vivareal-1", "fonte": "vivareal_playwright"}
    db = _db_com(tmp_path, monkeypatch, [a, b], ["fonte"])
    n = db.execute("SELECT COUNT(*), MAX(qtd_anuncios_agrupados) FROM tb_oportunidades_web").fetchone()
    assert n == (2, 1)
