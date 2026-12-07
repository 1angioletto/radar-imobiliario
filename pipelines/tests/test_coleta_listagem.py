"""Testes da coleta pela listagem OLX, validação e snapshots.

Rodar:  cd pipelines && ../venv/bin/python -m pytest tests -q
"""
import json
from pathlib import Path

import pytest

from radar_pipeline.comum import parsing as p
from radar_pipeline.comum.snapshot import compare_snapshots, herdar_campos, save_csv, load_csv_rows
from radar_pipeline.comum.validacao import validar
from radar_pipeline.portais.olx import PortalOlx

BOITUVA = {"nome": "Boituva", "uf": "SP", "slug": "boituva", "olx_regiao": "estado-sp/regiao-de-sorocaba"}


def _ad(list_id, cidade="Boituva", bairro="Centro", preco="R$ 450.000", size="120m²",
        categoria="Casas", tipo="Venda - casa em rua pública", old=None):
    return {
        "subject": f"Casa {list_id}",
        "priceValue": preco,
        "oldPrice": old,
        "professionalAd": True,
        "listId": list_id,
        "categoryName": categoria,
        "images": [{"original": f"https://img.olx.com.br/images/{list_id}.jpg"}],
        "location": f"{cidade}, {bairro}",
        "properties": [
            {"name": "real_estate_type", "value": tipo, "label": "Tipo"},
            {"name": "size", "value": size, "label": "Área construída"},
            {"name": "rooms", "value": "3", "label": "Quartos"},
            {"name": "bathrooms", "value": "2", "label": "Banheiros"},
            {"name": "garage_spaces", "value": "5+", "label": "Vagas"},
            {"name": "iptu", "value": "R$ 1.200", "label": "IPTU"},
        ],
        "url": f"https://sp.olx.com.br/regiao-de-sorocaba/imoveis/casa-{list_id}?x=1",
        "date": 1782270204,
        "imageCount": 12,
        "locationDetails": {"municipality": cidade, "neighbourhood": bairro, "uf": "SP"},
    }


def _html_listagem(ads: list[dict]) -> str:
    """Simula o payload RSC (`self.__next_f.push`) da OLX."""
    flight = '1:["$","$L19",null,' + json.dumps({"ads": ads}, ensure_ascii=False) + "]\n"
    return (
        "<html><body><script>self.__next_f.push([1,"
        + json.dumps(flight, ensure_ascii=False)
        + "])</script></body></html>"
    )


# ─── Parsing ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "texto,esperado",
    [("1.200 m²", 1200.0), ("148m²", 148.0), ("360,5 m²", 360.5), ("10.000m2", 10000.0), ("sem área", None)],
)
def test_parse_area_formato_brasileiro(texto, esperado):
    assert p.parse_area(texto) == esperado


def test_descricao_lixo_detectada():
    assert not p.descricao_valida("Ir para o menu principal Ir para o conteúdo da página")
    assert not p.descricao_valida("")
    assert p.descricao_valida("Casa térrea com 3 quartos e quintal amplo.")


# ─── Listagem OLX ────────────────────────────────────────────────────────────
def test_listagem_extrai_campos_estruturados():
    html = _html_listagem([_ad(1500000001, old="R$ 500.000")])
    linhas, info = PortalOlx().extrair_anuncios_listagem(html, BOITUVA, "casas")

    assert info["aproveitados"] == 1
    l = linhas[0]
    assert list(l) == p.FIELDS  # ordem = schema do BigQuery
    assert l["id_imovel"] == "1500000001"
    assert l["preco_anunciado"] == 450000.0
    assert l["preco_anterior"] == 500000.0
    assert l["bairro"] == "Centro"
    assert l["area_total_m2"] == 120.0
    assert (l["quartos"], l["banheiros"], l["vagas_garagem"]) == (3, 2, 5)
    assert l["iptu"] == 1200.0
    assert l["url_anuncio"].endswith("casa-1500000001")  # sem querystring
    assert l["data_publicacao"] == "2026-06-24"
    assert l["imagem_principal_url"].startswith("https://img.olx.com.br/")


def test_listagem_descarta_outras_cidades_e_categorias():
    html = _html_listagem([
        _ad(1, cidade="Sorocaba"),
        _ad(2, categoria="Apartamentos"),
        _ad(3),
        _ad(3),  # duplicado na mesma página
    ])
    linhas, info = PortalOlx().extrair_anuncios_listagem(html, BOITUVA, "casas")
    assert [l["id_imovel"] for l in linhas] == ["3"]
    assert info["outra_cidade"] == 1
    assert info["categoria:Apartamentos"] == 1


def test_aluguel_na_listagem_de_venda_e_descartado():
    html = _html_listagem([_ad(9, tipo="Aluguel - casa em rua pública")])
    linhas, info = PortalOlx().extrair_anuncios_listagem(html, BOITUVA, "casas")
    assert linhas == [] and info["finalidade:aluguel"] == 1


def test_listagem_de_aluguel():
    html = _html_listagem([
        _ad(10, preco="R$ 2.500", tipo="Aluguel - casa em rua pública"),
        _ad(11, tipo="Venda - casa em rua pública"),
    ])
    linhas, info = PortalOlx().extrair_anuncios_listagem(html, BOITUVA, "casas_aluguel")
    assert [l["id_imovel"] for l in linhas] == ["10"]
    assert linhas[0]["finalidade"] == "aluguel" and linhas[0]["preco_anunciado"] == 2500.0
    assert linhas[0]["tipo_imovel"] == "casa"
    assert info["finalidade:venda"] == 1


def test_apartamentos_e_urls_por_alvo():
    o = PortalOlx()
    html = _html_listagem([_ad(12, categoria="Apartamentos", tipo="Aluguel - apartamento padrão")])
    linhas, _ = o.extrair_anuncios_listagem(html, BOITUVA, "apartamentos_aluguel")
    assert linhas[0]["tipo_imovel"] == "apartamento"
    assert "/imoveis/aluguel/apartamentos/" in o.url_listagem(BOITUVA, "apartamentos_aluguel", 1)
    assert "/imoveis/venda/casas/" in o.url_listagem(BOITUVA, "casas", 2)
    assert o.prefixo_arquivo("casas") == "imoveis_olx_casas"
    assert o.prefixo_arquivo("terrenos") == "imoveis_olx"
    assert o.prefixo_arquivo("casas_aluguel") == "imoveis_olx_casas_aluguel"


def test_validacao_de_aluguel_usa_faixas_mensais():
    linhas = [
        _linha(id_imovel="ok", finalidade="aluguel", preco_anunciado=2500.0, area_total_m2=120.0),
        _linha(id_imovel="venda_perdida", finalidade="venda", preco_anunciado=2500.0),
        _linha(id_imovel="caro_demais", finalidade="aluguel", preco_anunciado=900_000.0),
    ]
    validas, quarentena, _ = validar(linhas, "aluguel")
    assert [l["id_imovel"] for l in validas] == ["ok"]
    assert {q["id_imovel"] for q in quarentena} == {"venda_perdida", "caro_demais"}


DEBUG_HTML = sorted((Path(__file__).resolve().parent.parent / "debug").glob("debug_olx_boituva_*.html"))


@pytest.mark.skipif(not DEBUG_HTML, reason="sem HTML real de debug salvo")
def test_listagem_pagina_real_salva():
    html = DEBUG_HTML[0].read_text(encoding="utf-8")
    linhas, info = PortalOlx().extrair_anuncios_listagem(html, BOITUVA, "casas")
    assert info["brutos"] >= 40
    assert len(linhas) >= 40
    assert sum(1 for l in linhas if l["bairro"]) / len(linhas) > 0.9
    assert all(l["preco_anunciado"] for l in linhas)


# ─── Validação ───────────────────────────────────────────────────────────────
def _linha(**kw):
    base = {f: None for f in p.FIELDS}
    base.update(id_imovel="1", tipo_imovel="casa", finalidade="venda",
                preco_anunciado=400000.0, area_total_m2=150.0, bairro="Centro")
    base.update(kw)
    return base


def test_validacao_quarentena_e_saneamento():
    linhas = [
        _linha(id_imovel="ok"),
        _linha(id_imovel="aluguel", finalidade="aluguel"),
        _linha(id_imovel="sem_preco", preco_anunciado=None),
        _linha(id_imovel="parcela", preco_anunciado=1500.0),
        _linha(id_imovel="area_10", area_total_m2=10.0),          # "10m²" digitado errado
        _linha(id_imovel="falsa_queda", preco_anterior=300000.0),  # anterior < atual
    ]
    validas, quarentena, problemas = validar(linhas)

    ids_validos = {l["id_imovel"] for l in validas}
    assert ids_validos == {"ok", "area_10", "falsa_queda"}
    assert {q["id_imovel"] for q in quarentena} == {"aluguel", "sem_preco", "parcela"}
    assert next(q for q in quarentena if q["id_imovel"] == "aluguel")["motivo_quarentena"] == "finalidade_aluguel"
    assert next(l for l in validas if l["id_imovel"] == "area_10")["area_total_m2"] is None
    assert next(l for l in validas if l["id_imovel"] == "falsa_queda")["preco_anterior"] is None
    assert problemas["area_suspeita"] == 1


# ─── Snapshots ───────────────────────────────────────────────────────────────
def test_data_coleta_nao_gera_falso_atualizado():
    antes = [_linha(id_imovel="1", data_coleta="2026-12-01")]
    depois = [_linha(id_imovel="1", data_coleta="2026-12-03")]
    novos, atualizados, removidos, _ = compare_snapshots(antes, depois, "2026-12-03 03:00:00")
    assert (novos, atualizados, removidos) == ([], [], [])


def test_mudanca_de_preco_gera_atualizado():
    antes = [_linha(id_imovel="1")]
    depois = [_linha(id_imovel="1", preco_anunciado=380000.0)]
    _, atualizados, _, _ = compare_snapshots(antes, depois, "2026-12-03 03:00:00")
    assert atualizados[0]["campos_alterados"] == "preco_anunciado"


def test_herdar_campos_preserva_descricao_do_historico():
    atuais = [_linha(id_imovel="1", descricao="")]
    anteriores = [_linha(id_imovel="1", descricao="Casa ampla")]
    assert herdar_campos(atuais, anteriores, ["descricao"]) == 1
    assert atuais[0]["descricao"] == "Casa ampla"


def test_save_csv_aceita_linhas_com_colunas_diferentes(tmp_path):
    destino = tmp_path / "h.csv"
    save_csv([{"a": 1}, {"a": 2, "b": 3}], destino)
    assert load_csv_rows(destino) == [{"a": "1", "b": ""}, {"a": "2", "b": "3"}]


# ─── Página do anúncio (initial-data) ────────────────────────────────────────
def test_detalhe_initial_data_extrai_descricao_coords_cep():
    import html as html_lib
    from radar_pipeline.portais.olx import extrair_detalhe_initial_data

    dados = {"ad": {
        "description": "Código: CA0021<br><br>Casa térrea &amp; piscina<br>3 quartos",
        "location": {"neighbourhood": "Portal dos Pássaros II", "municipality": "Boituva",
                     "uf": "SP", "zipcode": "18552198", "mapLati": -23.295359, "mapLong": -47.653345},
    }}
    html = f'<script id="initial-data" type="text/plain" data-json="{html_lib.escape(json.dumps(dados))}"></script>'
    d = extrair_detalhe_initial_data(html)

    assert d["descricao"] == "Código: CA0021\nCasa térrea & piscina\n3 quartos"
    assert (d["latitude"], d["longitude"]) == (-23.295359, -47.653345)
    assert d["endereco_texto"] == "Portal dos Pássaros II, Boituva - SP, CEP 18552-198"
    assert extrair_detalhe_initial_data("<html>sem dados</html>") is None


def test_banner_consorcio_nao_e_descricao():
    assert not p.descricao_valida("completa Consórcio fácil e sem burocracia! Novidade")


def test_inativo_nao_e_removido_de_novo_e_fica_no_historico():
    antes = [_linha(id_imovel="ativo", ativo="True"), _linha(id_imovel="velho", ativo="False")]
    depois = [_linha(id_imovel="novo")]
    novos, _, removidos, historico = compare_snapshots(antes, depois, "2026-12-03 03:00:00")
    assert [r["id_imovel"] for r in removidos] == ["ativo"]
    assert {r["id_imovel"] for r in novos} == {"novo"}
    assert {r["id_imovel"] for r in historico} == {"ativo", "velho", "novo"}


def test_inativo_que_reaparece_conta_como_novo():
    antes = [_linha(id_imovel="1", ativo="False")]
    novos, _, removidos, historico = compare_snapshots(antes, [_linha(id_imovel="1")], "x")
    assert [r["id_imovel"] for r in novos] == ["1"] and removidos == []
    assert historico[0]["ativo"] is True


# ─── Proteção contra remoções falsas ─────────────────────────────────────────
def test_cidade_incompleta_nao_gera_removidos():
    from radar_pipeline.runner import dividir_historico

    historico = [_linha(id_imovel=str(i), cidade="Boituva", ativo="True", data_ultima_captura="2026-12-03") for i in range(20)]
    historico += [_linha(id_imovel=f"s{i}", cidade="Sorocaba", ativo="True", data_ultima_captura="2026-12-03") for i in range(20)]
    atuais = [_linha(id_imovel=str(i), cidade="Boituva") for i in range(5)]       # 5/20: incompleta
    atuais += [_linha(id_imovel=f"s{i}", cidade="Sorocaba") for i in range(15)]  # 15/20: completa

    comparar, preservar, incompletas = dividir_historico(historico, atuais, 0.6, hoje="2026-12-04")
    assert set(incompletas) == {"Boituva"}
    _, _, removidos, _ = compare_snapshots(comparar, atuais, "2026-12-04 03:00:00")
    # Boituva: nenhum removido; Sorocaba: os 5 que sumiram
    assert sorted(r["id_imovel"] for r in removidos) == [f"s{i}" for i in range(15, 20)]
    # os 15 de Boituva não vistos ficam preservados como estavam
    assert sum(1 for r in preservar if r["cidade"] == "Boituva") == 15



def test_cidade_truncada_nao_gera_removidos():
    from radar_pipeline.runner import dividir_historico

    historico = [_linha(id_imovel=f"s{i}", cidade="Sorocaba", ativo="True", data_ultima_captura="2026-12-06") for i in range(30)]
    atuais = [_linha(id_imovel=f"s{i}", cidade="Sorocaba") for i in range(25)]  # 25/30: passaria no corte de 60%
    comparar, _, incompletas = dividir_historico(historico, atuais, 0.6, truncadas={"Sorocaba"}, hoje="2026-12-07")
    assert "Sorocaba" in incompletas
    _, _, removidos, _ = compare_snapshots(comparar, atuais, "2026-12-07 03:00:00")
    assert removidos == []


def test_dados_velhos_nao_servem_de_regua():
    """Terrenos de junho nunca mais vistos não podem travar a cidade como 'incompleta'."""
    from radar_pipeline.runner import dividir_historico

    velhos = [_linha(id_imovel=f"v{i}", cidade="Porto Feliz", ativo="True", data_ultima_captura="2026-06-18") for i in range(190)]
    recentes = [_linha(id_imovel=f"r{i}", cidade="Porto Feliz", ativo="True", data_ultima_captura="2026-12-06") for i in range(65)]
    atuais = [_linha(id_imovel=f"r{i}", cidade="Porto Feliz") for i in range(65)]
    comparar, _, incompletas = dividir_historico(velhos + recentes, atuais, 0.6, hoje="2026-12-07")
    assert incompletas == {}
    _, _, removidos, _ = compare_snapshots(comparar, atuais, "2026-12-07 03:00:00")
    assert len(removidos) == 190   # os velhos finalmente saem
