"""Login e permissões por plano (sem Firebase: token e conta simulados)."""
from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import auth
from app.config import get_settings
from app.schemas import Filtros


def _conta(**kw):
    base = dict(uid="u1", email="a@b.com", plano="Teste", modulos=["venda"], cidades=[], validade=None)
    return auth.Conta(**{**base, **kw})


def test_modulo_fora_do_plano_e_recusado():
    with pytest.raises(HTTPException) as e:
        auth.autorizar(Filtros(modulo="aluguel"), _conta())
    assert e.value.status_code == 403 and "Aluguel" in e.value.detail


def test_cidades_restritas_ao_plano():
    conta = _conta(cidades=["Boituva"])
    assert auth.autorizar(Filtros(), conta).cidades == ["Boituva"]                       # sem filtro → só as do plano
    assert auth.autorizar(Filtros(cidades=["Sorocaba"]), conta).cidades == ["Boituva"]   # fora do plano → ignorada
    assert auth.autorizar(Filtros(cidades=["Boituva", "Itu"]), conta).cidades == ["Boituva"]


def test_plano_vencido():
    ontem = date.today() - timedelta(days=1)
    with pytest.raises(HTTPException) as e:
        auth.exigir_plano_valido(_conta(validade=ontem))
    assert e.value.status_code == 402


@pytest.fixture
def cliente(monkeypatch):
    from app.main import app

    monkeypatch.setattr(get_settings(), "auth_obrigatorio", True)
    monkeypatch.setattr(get_settings(), "warmup_habilitado", False)
    return TestClient(app)


def test_api_exige_login(cliente):
    r = cliente.get("/api/stats")
    assert r.status_code == 401
    assert cliente.get("/api/health").status_code == 200  # health continua aberto


def test_api_recusa_modulo_e_token_invalido(cliente, monkeypatch):
    monkeypatch.setattr(auth, "validar_token", lambda t: {"sub": "u1", "email": "a@b.com"})
    monkeypatch.setattr(auth, "carregar_conta", lambda uid, email: _conta())
    r = cliente.get("/api/stats?modulo=aluguel", headers={"Authorization": "Bearer x"})
    assert r.status_code == 403
    conta = cliente.get("/api/conta", headers={"Authorization": "Bearer x"}).json()
    assert conta["modulos"] == ["venda"] and conta["vencida"] is False

    monkeypatch.undo()
    monkeypatch.setattr(get_settings(), "auth_obrigatorio", True)
    monkeypatch.setattr(auth, "_certificados", lambda: {})
    assert cliente.get("/api/stats", headers={"Authorization": "Bearer lixo"}).status_code == 401


# ─── Painel de administração ─────────────────────────────────────────────────
def test_admin_exige_papel(cliente, monkeypatch):
    monkeypatch.setattr(auth, "validar_token", lambda t: {"sub": "u1", "email": "a@b.com"})
    monkeypatch.setattr(auth, "carregar_conta", lambda uid, email: _conta())
    h = {"Authorization": "Bearer x"}
    assert cliente.get("/api/admin/usuarios", headers=h).status_code == 403
    assert cliente.get("/api/admin/resumo").status_code == 401

    from app.services import contas
    monkeypatch.setattr(auth, "carregar_conta", lambda uid, email: _conta(papel="admin", uid="adm"))
    monkeypatch.setattr(contas, "listar_usuarios", lambda busca="": [{"uid": "u9", "email": "c@d.com"}])
    assert cliente.get("/api/admin/usuarios", headers=h).json() == [{"uid": "u9", "email": "c@d.com"}]
    # admin não pode tirar o próprio acesso
    r = cliente.patch("/api/admin/usuarios/adm", json={"papel": "cliente"}, headers=h)
    assert r.status_code == 422


def test_plano_do_catalogo_valida_cidades(monkeypatch):
    from app.services import contas

    monkeypatch.setattr(contas, "obter_plano", lambda pid: {"id": pid, **contas.PLANOS_PADRAO[pid]})
    d = contas.dados_de_plano("imobiliaria", ["Boituva", "Sorocaba"])
    assert d["modulos"] == ["venda", "aluguel"] and d["cidades"] == ["Boituva", "Sorocaba"] and d["plano_id"] == "imobiliaria"
    with pytest.raises(ValueError):
        contas.dados_de_plano("venda", ["Boituva", "Sorocaba"])   # limite de 1 cidade
    with pytest.raises(ValueError):
        contas.dados_de_plano("venda", [])                         # precisa escolher a cidade
    assert contas.dados_de_plano("investidor", ["Boituva"])["cidades"] == []  # todas


def test_situacao_da_conta():
    from app.services import contas
    hoje = date.today()
    assert contas.situacao({"ativo": False}) == "desativado"
    assert contas.situacao({"validade": (hoje - timedelta(days=1)).isoformat()}) == "vencido"
    assert contas.situacao({"plano": "Teste grátis", "validade": (hoje + timedelta(days=3)).isoformat()}) == "teste"
    assert contas.situacao({"plano": "Venda", "plano_id": "venda", "validade": (hoje + timedelta(days=3)).isoformat()}) == "vencendo"
    assert contas.situacao({"plano": "Admin", "validade": None}) == "ativo"
