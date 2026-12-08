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
    monkeypatch.setattr(contas, "listar_usuarios", lambda busca="", segmento="": [{"uid": "u9", "email": "c@d.com"}])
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


# ─── Segmento (perfil escolhido no cadastro) ─────────────────────────────────
class _Snap:
    def __init__(self, dados):
        self._d = dados

    @property
    def exists(self):
        return self._d is not None

    def to_dict(self):
        return dict(self._d)


class _Ref:
    def __init__(self, banco, uid):
        self.banco, self.uid = banco, uid

    def get(self):
        return _Snap(self.banco.get(self.uid))

    def set(self, dados, merge=False):
        self.banco[self.uid] = {**(self.banco.get(self.uid) or {}), **dados} if merge else dict(dados)


class _Db:
    def __init__(self, contas):
        self.contas = contas

    def collection(self, _nome):
        return self

    def document(self, uid):
        return _Ref(self.contas, uid)


@pytest.mark.parametrize("segmento, esperado", [("pessoa", ["aluguel"]), ("imobiliaria", ["venda", "aluguel"])])
def test_segmento_libera_modulos_do_teste(monkeypatch, segmento, esperado):
    banco = {"u1": {"email": "a@b.com", "plano": "Teste grátis", "modulos": []}}
    monkeypatch.setattr(auth, "_db", lambda: _Db(banco))
    conta = auth.definir_segmento("u1", segmento)
    assert conta.segmento == segmento and conta.modulos == esperado
    assert banco["u1"]["modulos"] == esperado
    # não dá para trocar depois (senão bastaria trocar para ganhar módulos)
    with pytest.raises(HTTPException) as e:
        auth.definir_segmento("u1", "investidor")
    assert e.value.status_code == 409


def test_segmento_grava_origem_da_campanha_limpa(monkeypatch):
    banco = {"u1": {"email": "a@b.com", "plano": "Teste grátis", "modulos": []}}
    monkeypatch.setattr(auth, "_db", lambda: _Db(banco))
    origem = {"utm_source": " facebook ", "utm_campaign": "x" * 300, "pagina": "/entrar", "hack": "y", "utm_term": {"a": 1}}
    auth.definir_segmento("u1", "pessoa", origem)
    assert banco["u1"]["origem"] == {"utm_source": "facebook", "utm_campaign": "x" * 100, "pagina": "/entrar"}


def test_segmento_sem_origem_nao_grava_nada(monkeypatch):
    banco = {"u1": {"email": "a@b.com", "plano": "Teste grátis", "modulos": []}}
    monkeypatch.setattr(auth, "_db", lambda: _Db(banco))
    auth.definir_segmento("u1", "pessoa", {"hack": "y"})
    assert "origem" not in banco["u1"]
    assert auth.limpar_origem("texto") is None and auth.limpar_origem(None) is None


def test_segmento_nao_mexe_em_plano_pago_nem_aceita_invalido(monkeypatch):
    banco = {"u1": {"plano": "Venda", "plano_id": "venda", "modulos": ["venda"]}}
    monkeypatch.setattr(auth, "_db", lambda: _Db(banco))
    with pytest.raises(HTTPException) as e:
        auth.definir_segmento("u1", "hacker")
    assert e.value.status_code == 422
    assert auth.definir_segmento("u1", "pessoa").modulos == ["venda"]


def test_conta_nova_nasce_sem_modulos_ate_escolher_segmento(monkeypatch):
    banco: dict = {}
    monkeypatch.setattr(auth, "_db", lambda: _Db(banco))
    conta = auth.carregar_conta("u2", "novo@b.com")
    assert conta.modulos == [] and conta.segmento is None and conta.plano == "Teste grátis"


def test_rota_de_segmento(cliente, monkeypatch):
    monkeypatch.setattr(auth, "validar_token", lambda t: {"sub": "u1", "email": "a@b.com"})
    monkeypatch.setattr(auth, "carregar_conta", lambda uid, email: _conta(modulos=[]))
    from app.routers import conta as rota
    monkeypatch.setattr(rota, "definir_segmento", lambda uid, seg, origem=None: _conta(modulos=["aluguel"], segmento=seg))
    r = cliente.post("/api/conta/segmento", json={"segmento": "pessoa"}, headers={"Authorization": "Bearer x"})
    assert r.status_code == 200 and r.json()["segmento"] == "pessoa" and r.json()["modulos"] == ["aluguel"]
    assert {s["id"] for s in cliente.get("/api/conta/segmentos").json()} == {"pessoa", "imobiliaria", "corretor", "investidor"}
