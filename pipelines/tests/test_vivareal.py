"""VivaReal: leitura da listagem (payload RSC) e divisão por faixa de preço."""
import json
from urllib.parse import parse_qs, urlparse

import pytest

from radar_pipeline import runner
from radar_pipeline.portais.vivareal import PortalVivaReal, categoria_unidade, extrair_detalhe_html

CIDADE = {"nome": "Boituva", "uf": "SP", "slug": "boituva"}


def _ad(i, preco=450_000, cidade="Boituva", unit="HOME", negocio="SALE", area=120, coords=True):
    bloco = {"iptu": 90, "value": preco, "condominium": 0, "period": "MONTHLY" if negocio == "RENTAL" else None,
             "values": [preco]}
    return {
        "id": str(2900000000 + i),
        "prices": {"rental": bloco if negocio == "RENTAL" else None, "sale": bloco if negocio == "SALE" else None},
        "title": f"Casa para comprar com {area} m², 3 quartos",
        "href": f"https://www.vivareal.com.br/imovel/casa-3-quartos-centro-{area}m2-id-{2900000000 + i}/",
        "business": negocio,
        "address": {
            "city": cidade, "stateAcronym": "SP", "neighborhood": "Centro",
            "street": "Rua A", "streetNumber": "10",
            "coordinates": {"latitude": -23.28, "longitude": -47.67} if coords else "$undefined",
        },
        "medias": {"images": [{"dangerousSrc": "https://resizedimgs.vivareal.com/img/vr-listing/abc/{description}.webp?action={action}&dimension={width}x{height}"}]},
        "amenities": {"usableAreas": [area], "bedrooms": [3], "bathrooms": [2], "parkingSpaces": [2]},
        "advertiser": {"name": "Imobiliária X"},
        "description": "$71",
        "unitType": unit,
    }


def _html(ads, total=None):
    dados = {"totalCount": len(ads) if total is None else total, "listings": ads}
    chunk = json.dumps("18:" + json.dumps(dados))
    return f"<html><script>self.__next_f.push([1,{chunk}])</script></html>"


def test_listagem_extrai_campos_e_coordenadas():
    linhas, info = PortalVivaReal().extrair_anuncios_listagem(_html([_ad(1)], total=684), CIDADE, "casas")
    assert info["total"] == 684 and info["aproveitados"] == 1
    l = linhas[0]
    assert l["id_imovel"] == "vivareal-2900000001"
    assert l["preco_anunciado"] == 450_000 and l["area_total_m2"] == 120
    assert (l["quartos"], l["banheiros"], l["vagas_garagem"]) == (3, 2, 2)
    assert (l["latitude"], l["longitude"]) == (-23.28, -47.67)
    assert l["bairro"] == "Centro" and l["endereco_texto"] == "Rua A 10, Centro, Boituva - SP"
    assert l["descricao"] == ""  # "$71" é referência RSC, não texto
    assert "{" not in l["imagem_principal_url"]
    assert l["fonte"] == "vivareal_playwright" and l["finalidade"] == "venda"


def test_listagem_descarta_vizinhas_e_outras_categorias():
    ads = [_ad(1), _ad(2, cidade="Itupeva"), _ad(3, unit="APARTMENT"), _ad(4, unit="CONDOMINIUM", coords=False)]
    linhas, info = PortalVivaReal().extrair_anuncios_listagem(_html(ads), CIDADE, "casas")
    assert [l["id_imovel"][-1] for l in linhas] == ["1", "4"]
    assert info["outra_cidade"] == 1 and info["categoria:APARTMENT"] == 1
    assert linhas[1]["latitude"] is None  # "$undefined" não quebra


def test_listagem_de_aluguel_usa_preco_mensal():
    ads = [_ad(1, preco=2500, negocio="RENTAL"), _ad(2)]
    linhas, info = PortalVivaReal().extrair_anuncios_listagem(_html(ads), CIDADE, "casas_aluguel")
    assert len(linhas) == 1 and linhas[0]["preco_anunciado"] == 2500 and linhas[0]["finalidade"] == "aluguel"
    assert info["sem_preco_da_finalidade"] == 1


@pytest.mark.parametrize("unit,esperado", [
    ("HOME", "casas"), ("TWO_STORY_HOUSE", "casas"), ("APARTMENT", "apartamentos"), ("KITNET", "apartamentos"),
    ("RESIDENTIAL_ALLOTMENT_LAND", "terrenos"), ("CONDOMINIUM", None),
])
def test_categoria_unidade(unit, esperado):
    assert categoria_unidade(unit) == esperado


def test_urls_com_faixa_e_pagina():
    v = PortalVivaReal()
    assert v.url_listagem(CIDADE, "terrenos", 1) == "https://www.vivareal.com.br/venda/sp/boituva/lote-terreno_residencial/"
    assert v.url_listagem(CIDADE, "apartamentos_aluguel", 3, (1000, 1500)) == (
        "https://www.vivareal.com.br/aluguel/sp/boituva/apartamento_residencial/?precoMinimo=1000&precoMaximo=1499&pagina=3"
    )
    assert v.url_listagem(CIDADE, "casas", 2, (0, 150_000)).endswith("?precoMaximo=149999&pagina=2")


def test_detalhe_le_descricao_do_json_ld_e_data():
    ld = json.dumps({"@type": "Product", "description": "Casa ampla \n  com piscina"})
    flight = json.dumps('5:{"createdAt":"2026-08-31T17:14:44.004Z"}')
    html = (f'<script type="application/ld+json">{ld}</script>'
            f"<script>self.__next_f.push([1,{flight}])</script>")
    assert extrair_detalhe_html(html) == {"descricao": "Casa ampla\ncom piscina", "data_publicacao": "2026-08-31"}


# ─── Paginação com faixas de preço (navegador simulado) ─────────────────────
class _Resp:
    def __init__(self, status):
        self.status = status


class _PaginaFalsa:
    """Simula o VivaReal: 30 por página, até 2 páginas por busca (teto baixo)."""

    def __init__(self, ads, max_paginas=2, status=200):
        self.ads, self.max_paginas, self.status, self.urls, self._html = ads, max_paginas, status, [], ""

    def goto(self, url, **kw):
        self.urls.append(url)
        q = {k: int(v[0]) for k, v in parse_qs(urlparse(url).query).items()}
        pagina = q.get("pagina", 1)
        if self.status == 404 or pagina > self.max_paginas:
            self._html = "<html>404</html>"
            return _Resp(404)
        lo, hi = q.get("precoMinimo", 0), q.get("precoMaximo", 10**12)
        sel = [a for a in self.ads if lo <= a["prices"]["sale"]["value"] <= hi]
        self._html = _html(sel[(pagina - 1) * 30: pagina * 30], total=len(sel))
        return _Resp(200)

    def content(self):
        return self._html

    def wait_for_timeout(self, ms):
        pass


@pytest.fixture
def portal_rapido(monkeypatch):
    monkeypatch.setattr(runner.config, "PAUSA_ENTRE_PAGINAS_S", 0)
    v = PortalVivaReal()
    v.max_paginas = 2  # limite de 60 por busca
    v.salvar_debug = lambda *a, **k: None
    return v


def test_busca_pequena_pagina_ate_o_total(portal_rapido):
    page = _PaginaFalsa([_ad(i, preco=100_000 + i) for i in range(45)])
    truncadas = set()
    linhas = runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, truncadas)
    assert len(linhas) == 45 and len(page.urls) == 2 and not truncadas


def test_busca_grande_e_dividida_por_preco_sem_perder_anuncios(portal_rapido):
    # 200 anúncios entre R$ 100 mil e R$ 300 mil: a faixa 250–350 mil ainda
    # passa do limite (60) e é dividida de novo.
    ads = [_ad(i, preco=100_000 + i * 1000) for i in range(200)]
    page = _PaginaFalsa(ads)
    truncadas = set()
    linhas = runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, truncadas)
    assert len(linhas) == 200
    assert len({l["id_imovel"] for l in linhas}) == 200
    assert not truncadas


def test_faixa_indivisivel_marca_cidade_truncada(portal_rapido):
    page = _PaginaFalsa([_ad(i, preco=200_000) for i in range(100)])  # todos com o mesmo preço
    truncadas = set()
    runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, truncadas)
    assert truncadas == {"Boituva"}


def test_cidade_sem_cobertura_404(portal_rapido):
    page = _PaginaFalsa([], status=404)
    truncadas = set()
    assert runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, truncadas) == []
    assert len(page.urls) == 1 and not truncadas


def test_estado_envia_so_historicos_alterados(tmp_path, monkeypatch):
    import os

    from radar_pipeline import estado

    a, b = tmp_path / "imoveis_olx_casas_historico.csv", tmp_path / "imoveis_vivareal_casas_historico.csv"
    a.write_text("x"), b.write_text("x")
    monkeypatch.setattr(estado, "_baixados", {a.name: a.stat().st_mtime, b.name: b.stat().st_mtime})
    os.utime(b, (b.stat().st_mtime + 10, b.stat().st_mtime + 10))  # só o VivaReal foi reescrito
    novo = tmp_path / "imoveis_vivareal_terrenos_historico.csv"
    novo.write_text("x")
    assert [estado.alterado(f) for f in (a, b, novo)] == [False, True, True]


class _PaginaQueBloqueia(_PaginaFalsa):
    """Responde 403 entre os acessos `de` e `ate` (contando a partir de 1)."""

    def __init__(self, ads, de, ate):
        super().__init__(ads)
        self.de, self.ate, self.n = de, ate, 0

    def goto(self, url, **kw):
        self.n += 1
        if self.de <= self.n <= self.ate:
            self.urls.append(url)
            self._html = "<html>Access denied</html>"
            return _Resp(403)
        return super().goto(url, **kw)


@pytest.fixture
def sem_espera(monkeypatch):
    monkeypatch.setattr(runner.config, "ESPERA_BLOQUEIO_S", 0)
    monkeypatch.setattr(runner.config, "ESPERAS_BLOQUEIO", 2)


def test_bloqueio_passageiro_espera_e_continua(portal_rapido, sem_espera):
    page = _PaginaQueBloqueia([_ad(i, preco=100_000 + i) for i in range(45)], de=2, ate=2)
    linhas = runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, set())
    assert len(linhas) == 45


def test_bloqueio_persistente_interrompe_a_cidade(portal_rapido, sem_espera):
    page = _PaginaQueBloqueia([_ad(i, preco=100_000 + i) for i in range(45)], de=2, ate=99)
    with pytest.raises(runner.PortalBloqueado):
        runner._coletar_por_listagem(portal_rapido, page, CIDADE, "casas", 50, set())


def test_cidade_alternada_entra_dia_sim_dia_nao_e_por_ultimo():
    from datetime import date, timedelta

    from radar_pipeline import config

    cidades = [{"nome": n, "slug": s} for n, s in [("Boituva", "boituva"), ("Sorocaba", "sorocaba"), ("Itu", "itu")]]
    d = date(2026, 12, 8)
    dias = [config.cidades_do_dia(cidades, d + timedelta(days=i), ["sorocaba"]) for i in range(4)]
    com = [[c["slug"] for c in hoje] for hoje, _ in dias]
    assert sum("sorocaba" in c for c in com) == 2              # 2 de 4 dias
    assert ("sorocaba" in com[0]) != ("sorocaba" in com[1])    # alterna
    for c in com:
        if "sorocaba" in c:
            assert c == ["boituva", "itu", "sorocaba"]         # por último
        else:
            assert c == ["boituva", "itu"]
    assert config.cidades_do_dia(cidades, d, [])[0] == cidades  # sem alternância: tudo, na ordem
