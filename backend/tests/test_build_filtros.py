"""Testes das funções puras do serviço de dados (não requerem GCP)."""
from app.schemas import Filtros
from app.services.bigquery import ORDENACOES, _build_filtros


def test_sem_filtros_gera_apenas_params_base():
    clausulas, params = _build_filtros(Filtros())
    assert clausulas == ""
    nomes = {p.name for p in params}
    assert nomes == {"preco_minimo", "finalidade", "aluguel_regex"}


def test_modulo_define_finalidade_e_preco_minimo():
    _, venda = _build_filtros(Filtros())
    _, aluguel = _build_filtros(Filtros(modulo="aluguel"))
    valor = lambda ps, n: next(p.value for p in ps if p.name == n)
    assert valor(venda, "finalidade") == "venda" and valor(venda, "preco_minimo") == 30000
    assert valor(aluguel, "finalidade") == "aluguel" and valor(aluguel, "preco_minimo") == 300


def test_filtros_completos_geram_clausulas_e_params():
    filtros = Filtros(
        cidades=["Boituva"],
        bairros=["Centro"],
        tipos=["Casa"],
        classificacoes=["FORTE"],
        score_min=50,
        desconto_min=10,
        busca="portal",
    )
    clausulas, params = _build_filtros(filtros)
    for trecho in ["@cidades", "@bairros", "@tipos", "@classificacoes",
                   "@score_min", "@desconto_min", "@busca"]:
        assert trecho in clausulas
    nomes = {p.name for p in params}
    assert {"cidades", "bairros", "tipos", "classificacoes",
            "score_min", "desconto_min", "busca"} <= nomes


def test_busca_escapa_regex():
    _, params = _build_filtros(Filtros(busca="casa (2 quartos)"))
    busca = next(p for p in params if p.name == "busca")
    assert "\\(" in busca.value


def test_ordenacoes_validas():
    assert set(ORDENACOES) == {"score", "desconto", "preco_asc", "preco_desc", "rentabilidade"}
