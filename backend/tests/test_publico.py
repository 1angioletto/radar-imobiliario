"""Vitrine pública: só cidades atendidas, poucos imóveis e sem dados do produto pago."""
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.routers import publico
from app.services import bigquery as bq

LINHA = {
    "id_imovel": "123", "titulo": "Apto secreto", "url_anuncio": "https://olx/123", "latitude": -23.2, "longitude": -47.5,
    "bairro": "Centro", "tipo_imovel": "apartamento", "preco": 1800.0, "area_total_m2": 80.0, "quartos": 2,
    "banheiros": 1, "vagas_garagem": 1, "percentual_abaixo_mediana": 40.0, "classificacao": "Oportunidade forte",
    "imagem_url": "https://img/1.jpg",
}


def _mock(monkeypatch, chamadas):
    monkeypatch.setattr(bq, "obter_facets", lambda m: {"cidades": ["Boituva", "Porto Feliz", "Tatuí"]})

    def listar(filtros, page, page_size, ordenar):
        chamadas.append((filtros, page_size))
        return [LINHA] * page_size, 186

    monkeypatch.setattr(bq, "listar_imoveis", listar)
    monkeypatch.setattr(bq, "obter_stats", lambda f: {"kpis": {
        "bairros": 29, "oportunidades_fortes": 27, "desconto_medio": 21.3, "preco_mediano": 3400.0}})


def test_vitrine_sem_login_e_sem_dados_pagos(monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_obrigatorio", True)  # rota pública mesmo com login obrigatório
    chamadas = []
    _mock(monkeypatch, chamadas)
    r = TestClient(app).get("/api/publico/vitrine/boituva")
    assert r.status_code == 200
    d = r.json()
    assert d["cidade"] == "Boituva" and d["modulo"] == "aluguel" and d["total"] == 186 and d["oportunidades_fortes"] == 27
    assert len(d["amostra"]) == publico.TAMANHO_AMOSTRA
    item = d["amostra"][0]
    assert not {"url_anuncio", "titulo", "id_imovel", "latitude", "longitude"} & item.keys()
    assert item["preco_normal"] == 3000  # 1800 / (1 - 0,40)
    filtros, tamanho = chamadas[0]
    assert filtros.cidades == ["Boituva"] and filtros.modulo == "aluguel" and tamanho == publico.TAMANHO_AMOSTRA


def test_vitrine_resolve_acento_e_espaco_e_recusa_cidade_fora(monkeypatch):
    _mock(monkeypatch, [])
    cliente = TestClient(app)
    assert cliente.get("/api/publico/vitrine/porto-feliz").json()["cidade"] == "Porto Feliz"
    assert cliente.get("/api/publico/vitrine/tatui").json()["cidade"] == "Tatuí"
    assert cliente.get("/api/publico/vitrine/sao-paulo").status_code == 404
    assert cliente.get("/api/publico/vitrine/boituva?modulo=outro").status_code == 422


def test_preco_normal_ignora_valores_sem_sentido():
    assert publico._preco_normal(1000, None) is None
    assert publico._preco_normal(1000, -5) is None
    assert publico._preco_normal(1000, 100) is None


def test_cidades_publicas_com_slug(monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_obrigatorio", True)
    _mock(monkeypatch, [])
    r = TestClient(app).get("/api/publico/cidades")
    assert r.status_code == 200
    assert r.json() == [
        {"cidade": "Boituva", "slug": "boituva"},
        {"cidade": "Porto Feliz", "slug": "porto-feliz"},
        {"cidade": "Tatuí", "slug": "tatui"},
    ]
