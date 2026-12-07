"""Tabela de preços e equipe (titular + usuários)."""
from datetime import date, timedelta

import pytest

from app import auth
from app.services import contas, equipe, precos
from tests.test_pagamentos import TABELA, _Db

T = {**precos.PADRAO, **TABELA}


def test_cotacao_por_modulo_cidade_pacote_e_usuarios():
    c = precos.cotar(T, ["aluguel"], 3, 1)
    assert c["total"] == 3 * 2990 and c["desconto"] == 0 and c["valor_usuarios"] == 0
    c = precos.cotar(T, ["aluguel", "venda"], 1, 1)
    assert c["desconto_pct"] == 20 and c["total"] == round((2990 + 4990) * 0.8)
    c = precos.cotar(T, ["venda"], 1, 3)
    assert c["usuarios_extras"] == 2 and c["total"] == 4990 + 2 * 1500
    for args in ([[], 1, 1], [["venda"], 0, 1], [["venda"], 6, 1], [["venda"], 1, 11]):
        with pytest.raises(ValueError):
            precos.cotar(T, *args)


def test_tabela_salva_com_limites(monkeypatch):
    banco = _Db()
    monkeypatch.setattr(precos, "_db", lambda: banco)
    assert precos.obter_tabela()["modulos"] == {"aluguel": 0, "venda": 0}  # padrão: nada à venda
    t = precos.salvar_tabela({"modulos": {"aluguel": -5, "venda": 4990, "hack": 1}, "desconto_pacote_pct": 150, "usuarios_incluidos": 0})
    assert t["modulos"] == {"venda": 4990, "aluguel": 0} and t["desconto_pacote_pct"] == 90 and t["usuarios_incluidos"] == 1
    assert precos.obter_tabela()["modulos"]["venda"] == 4990


@pytest.fixture
def banco(monkeypatch):
    b = _Db()
    for mod in (auth, equipe):
        monkeypatch.setattr(mod, "_db", lambda: b)
    monkeypatch.setattr(contas, "uid_por_email", lambda e: {"corretor@x.com": "u2", "outro@x.com": "u3"}.get(e))
    hoje = date.today()
    b.collection("contas").document("dono").set({
        "email": "dono@imob.com", "plano": "Aluguel + Venda · 2 cidades · 3 usuários", "plano_id": "sob_medida",
        "modulos": ["venda", "aluguel"], "cidades": ["Boituva"], "usuarios": 3, "validade": (hoje + timedelta(days=20)).isoformat(),
        "segmento": "imobiliaria",
    })
    b.collection("contas").document("u2").set({"email": "corretor@x.com", "plano": "Teste grátis", "modulos": ["venda"],
                                                "validade": (hoje - timedelta(days=1)).isoformat()})
    return b


def _titular(b):
    return auth._para_conta("dono", b.cols["contas"]["dono"])


def test_equipe_convida_usa_plano_do_titular_e_respeita_vagas(banco):
    t = _titular(banco)
    assert equipe.convidar(t, "corretor@x.com")["situacao"] == "ativo"      # já tinha cadastro
    assert equipe.convidar(t, "novo@x.com")["situacao"] == "convidado"     # sem cadastro: convite
    assert equipe.listar(t)["vagas"] == 0
    with pytest.raises(equipe.ErroEquipe):                                 # 3 usuários = dono + 2
        equipe.convidar(t, "mais@x.com")

    membro = auth.com_plano_do_titular(auth._para_conta("u2", banco.cols["contas"]["u2"]))
    assert membro.modulos == ["venda", "aluguel"] and membro.cidades == ["Boituva"] and not membro.vencida

    # convidado sem cadastro entra já na equipe no 1º acesso
    novo = auth.com_plano_do_titular(auth.carregar_conta("u9", "novo@x.com"))
    assert novo.titular == "dono" and novo.modulos == ["venda", "aluguel"] and novo.segmento == "imobiliaria"


def test_equipe_remove_e_bloqueia_casos_errados(banco):
    t = _titular(banco)
    equipe.convidar(t, "corretor@x.com")
    equipe.remover(t, "corretor@x.com")
    fora = auth.com_plano_do_titular(auth._para_conta("u2", banco.cols["contas"]["u2"]))
    assert fora.titular is None and fora.modulos == [] and fora.vencida
    with pytest.raises(equipe.ErroEquipe):
        equipe.convidar(t, "dono@imob.com")        # o próprio e-mail
    with pytest.raises(equipe.ErroEquipe):
        equipe.convidar(t, "invalido")
    membro = auth._para_conta("u2", {"email": "corretor@x.com", "titular": "dono"})
    with pytest.raises(equipe.ErroEquipe):
        equipe.convidar(membro, "outro@x.com")       # membro não convida
    # titular desativado: equipe perde o acesso
    banco.cols["contas"]["dono"]["ativo"] = False
    assert auth.com_plano_do_titular(membro).modulos == []
