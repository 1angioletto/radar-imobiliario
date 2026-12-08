"""Pagamentos (Asaas simulado + Firestore em memória)."""
import copy
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.config import get_settings
from app.services import precos
from app.services import pagamentos as pg


# ─── Firestore em memória (só o que o módulo usa) ────────────────────────────
class _JaExiste(Exception):
    pass


_JaExiste.__name__ = "AlreadyExists"


class _Snap:
    def __init__(self, id_, d):
        self.id, self._d = id_, d

    @property
    def exists(self):
        return self._d is not None

    def to_dict(self):
        return None if self._d is None else dict(self._d)


class _Doc:
    def __init__(self, col, id_):
        self.col, self.id = col, id_

    def get(self):
        return _Snap(self.id, self.col.get(self.id))

    def set(self, d, merge=False):
        self.col[self.id] = {**(self.col.get(self.id) or {}), **d} if merge else dict(d)

    def create(self, d):
        if self.id in self.col:
            raise _JaExiste("already exists")
        self.col[self.id] = dict(d)

    def delete(self):
        self.col.pop(self.id, None)


class _Col:
    def __init__(self, dados):
        self.dados, self._filtro = dados, None

    def document(self, id_):
        return _Doc(self.dados, id_)

    def where(self, campo, _op, valor):
        c = _Col(self.dados)
        c._filtro = (campo, valor)
        return c

    def limit(self, _n):
        return self

    def stream(self):
        for k, v in list(self.dados.items()):
            if not self._filtro or v.get(self._filtro[0]) == self._filtro[1]:
                yield _Snap(k, v)


class _Db:
    def __init__(self):
        self.cols: dict[str, dict] = {}

    def collection(self, nome):
        return _Col(self.cols.setdefault(nome, {}))


TABELA = {"modulos": {"aluguel": 2990, "venda": 4990}, "desconto_pacote_pct": 20, "usuarios_incluidos": 1,
          "preco_usuario_extra": 1500, "max_cidades": 5, "max_usuarios": 10, "dias_avulso": 30}


@pytest.fixture
def db(monkeypatch):
    banco = _Db()
    monkeypatch.setattr(pg, "_db", lambda: banco)
    monkeypatch.setattr(precos, "_db", lambda: banco)
    monkeypatch.setattr(pg, "cidades_disponiveis", lambda: {"Boituva", "Sorocaba", "Itu"})
    banco.collection("config").document("precos").set(copy.deepcopy(TABELA))
    banco.collection("contas").document("u1").set({"email": "a@b.com", "plano": "Teste grátis", "modulos": ["aluguel"]})
    return banco


class _Asaas:
    """Asaas simulado: registra as chamadas e responde como a API."""

    def __init__(self):
        self.chamadas, self.pagamentos = [], {}

    def __call__(self, metodo, caminho, **kw):
        self.chamadas.append((metodo, caminho, kw.get("json")))
        if (metodo, caminho) == ("GET", "/customers"):
            return {"data": []}
        if (metodo, caminho) == ("POST", "/customers"):
            return {"id": "cus_1"}
        if (metodo, caminho) == ("POST", "/payments"):
            return {"id": "pay_1", "invoiceUrl": "https://asaas/i/1"}
        if (metodo, caminho) == ("POST", "/subscriptions"):
            return {"id": "sub_1"}
        if caminho == "/subscriptions/sub_1/payments":
            return {"data": [{"id": "pay_s1", "invoiceUrl": "https://asaas/i/s1"}]}
        if metodo == "GET" and caminho.startswith("/payments/"):
            return self.pagamentos[caminho.split("/")[-1]]
        if metodo == "DELETE":
            return {"deleted": True}
        raise AssertionError(f"chamada inesperada {metodo} {caminho}")


@pytest.fixture
def api_asaas(monkeypatch):
    falso = _Asaas()
    monkeypatch.setattr(pg, "asaas", falso)
    return falso


CONTA = auth.Conta(uid="u1", email="a@b.com", modulos=["aluguel"], segmento="pessoa")
CPF = "529.982.247-25"  # válido (dígitos verificadores)


def test_cpf_cnpj():
    assert pg.cpf_cnpj_valido(CPF) and pg.cpf_cnpj_valido("11.222.333/0001-81")
    assert not pg.cpf_cnpj_valido("111.111.111-11") and not pg.cpf_cnpj_valido("529.982.247-24")
    assert not pg.cpf_cnpj_valido("123")


def test_checkout_avulso_e_credito_unico(db, api_asaas):
    r = pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    assert r["url"] == "https://asaas/i/1"
    criado = next(c for c in api_asaas.chamadas if c[1] == "/payments")[2]
    assert criado["billingType"] == "UNDEFINED" and criado["value"] == 29.9 and criado["externalReference"] == r["pedido"]

    api_asaas.pagamentos["pay_1"] = {"id": "pay_1", "status": "RECEIVED", "value": 29.9}
    evento = {"id": "evt_1", "event": "PAYMENT_RECEIVED", "payment": {"id": "pay_1", "externalReference": r["pedido"]}}
    assert pg.processar_webhook(evento) == "creditado"
    conta = db.cols["contas"]["u1"]
    assert conta["plano_id"] == "sob_medida" and conta["modulos"] == ["aluguel"] and conta["cidades"] == ["Boituva"]
    assert conta["plano"] == "Aluguel · 1 cidade" and conta["usuarios"] == 1
    assert conta["validade"] == (date.today() + timedelta(days=30)).isoformat()
    # webhook repetido (ou CONFIRMED + RECEIVED) não credita de novo
    assert pg.processar_webhook(evento) == "já creditado"
    assert db.cols["contas"]["u1"]["validade"] == conta["validade"]


def test_webhook_confere_status_e_valor_na_fonte(db, api_asaas):
    r = pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    ev = {"event": "PAYMENT_CONFIRMED", "payment": {"id": "pay_1", "externalReference": r["pedido"]}}
    api_asaas.pagamentos["pay_1"] = {"id": "pay_1", "status": "PENDING", "value": 29.9}
    assert pg.processar_webhook(ev).startswith("ignorado")       # corpo diz pago, API diz pendente
    api_asaas.pagamentos["pay_1"] = {"id": "pay_1", "status": "CONFIRMED", "value": 1.0}
    assert pg.processar_webhook(ev).startswith("ignorado")       # valor menor que o pedido
    assert "plano_id" not in db.cols["contas"]["u1"]


def test_assinatura_mensal_renova_a_partir_do_fim(db, api_asaas):
    r = pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "mensal", "Ana Souza", CPF, aceite_termos=True)
    assert r["url"] == "https://asaas/i/s1"
    assert db.cols["contas"]["u1"]["assinatura"]["status"] == "aguardando"
    pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "mensal", "Ana Souza", CPF, aceite_termos=True)  # tentou de novo antes de pagar
    assert ("DELETE", "/subscriptions/sub_1", None) in api_asaas.chamadas  # a pendente anterior é removida
    api_asaas.chamadas.clear()
    with pytest.raises(pg.ErroPagamento):  # já tem assinatura (aguardando não bloqueia; ativa bloqueia)
        db.cols["contas"]["u1"]["assinatura"]["status"] = "ativa"
        pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "mensal", "Ana Souza", CPF, aceite_termos=True)

    # cobranças da assinatura chegam ligadas pelo campo subscription
    for i, pid in enumerate(["pay_s1", "pay_s2"], start=1):
        api_asaas.pagamentos[pid] = {"id": pid, "status": "RECEIVED", "value": 29.9}
        assert pg.processar_webhook({"event": "PAYMENT_RECEIVED", "payment": {"id": pid, "subscription": "sub_1"}}) == "creditado"
        assert db.cols["contas"]["u1"]["validade"] == (date.today() + timedelta(days=31 * i)).isoformat()
    assert db.cols["contas"]["u1"]["assinatura"]["status"] == "ativa"

    assert pg.cancelar_assinatura("u1")["status"] == "cancelada"
    assert ("DELETE", "/subscriptions/sub_1", None) in api_asaas.chamadas


def test_checkout_recusa_dados_ruins(db, api_asaas):
    with pytest.raises(pg.ErroPagamento):
        pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana", "000.000.000-00", aceite_termos=True)
    with pytest.raises(pg.ErroPagamento):  # cidade não atendida
        pg.checkout(CONTA, ["aluguel"], ["Paris"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    with pytest.raises(pg.ErroPagamento):  # sem módulo
        pg.checkout(CONTA, [], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    with pytest.raises(pg.ErroPagamento):  # acima do limite de usuários
        pg.checkout(CONTA, ["venda"], ["Boituva"], 50, "avulso", "Ana Souza", CPF, aceite_termos=True)
    with pytest.raises(pg.ErroPagamento):  # membro de equipe não compra plano próprio
        pg.checkout(CONTA.model_copy(update={"titular": "dono"}), ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    db.cols["config"]["precos"]["modulos"]["aluguel"] = 0
    with pytest.raises(pg.ErroPagamento):  # módulo sem preço não é vendido
        pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    assert not api_asaas.chamadas


def test_imobiliaria_pacote_cidades_e_usuarios(db, api_asaas):
    r = pg.checkout(CONTA, ["venda", "aluguel"], ["Sorocaba", "Boituva"], 4, "mensal", "Imob LTDA", "11.222.333/0001-81", aceite_termos=True)
    # (49,90 + 29,90) × 2 cidades = 159,60 − 20% = 127,68 + 3 usuários extras × 15,00 = 172,68
    assert r["cotacao"]["total"] == 17268
    assert next(c for c in api_asaas.chamadas if c[1] == "/subscriptions")[2]["value"] == 172.68
    api_asaas.pagamentos["pay_s1"] = {"id": "pay_s1", "status": "CONFIRMED", "value": 172.68}
    assert pg.processar_webhook({"event": "PAYMENT_CONFIRMED", "payment": {"id": "pay_s1", "subscription": "sub_1"}}) == "creditado"
    conta = db.cols["contas"]["u1"]
    assert conta["modulos"] == ["venda", "aluguel"] and conta["cidades"] == ["Boituva", "Sorocaba"] and conta["usuarios"] == 4
    assert conta["plano"] == "Venda + Aluguel · 2 cidades · 4 usuários"


def test_webhook_exige_token(monkeypatch):
    from app.main import app

    monkeypatch.setattr(get_settings(), "warmup_habilitado", False)
    cliente = TestClient(app)
    monkeypatch.setattr(get_settings(), "asaas_webhook_token", "")
    assert cliente.post("/api/pagamentos/webhook", json={}).status_code == 503   # sem token configurado: recusa tudo
    monkeypatch.setattr(get_settings(), "asaas_webhook_token", "segredo")
    assert cliente.post("/api/pagamentos/webhook", json={}, headers={"asaas-access-token": "errado"}).status_code == 401
    monkeypatch.setattr(pg, "processar_webhook", lambda ev: "ignorado")
    r = cliente.post("/api/pagamentos/webhook", json={"event": "X"}, headers={"asaas-access-token": "segredo"})
    assert r.status_code == 200 and r.json()["resultado"] == "ignorado"


def test_checkout_sem_chave_responde_503(monkeypatch, db):
    from app.main import app

    monkeypatch.setattr(get_settings(), "warmup_habilitado", False)
    monkeypatch.setattr(get_settings(), "asaas_api_key", "")
    r = TestClient(app).post("/api/pagamentos/checkout", json={
        "modulos": ["aluguel"], "cidades": ["Boituva"], "forma": "avulso", "nome": "Ana Souza", "cpf_cnpj": CPF, "aceite_termos": True})
    assert r.status_code == 503


def test_checkout_exige_aceite_dos_termos(db):
    with pytest.raises(ValueError, match="Termos"):
        pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF)


def test_pedido_guarda_versao_dos_termos(db, api_asaas):
    r = pg.checkout(CONTA, ["aluguel"], ["Boituva"], 1, "avulso", "Ana Souza", CPF, aceite_termos=True)
    pedido = db.collection("pedidos").document(r["pedido"]).get().to_dict()
    assert pedido["termos_aceitos"]["versao"] == pg.TERMOS_VERSAO


def test_segredos_sem_quebra_de_linha(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("RADAR_ASAAS_API_KEY", "$aact_hmlg_abc\n")
    monkeypatch.setenv("RADAR_ASAAS_WEBHOOK_TOKEN", " tok \n")
    s = Settings()
    assert s.asaas_api_key == "$aact_hmlg_abc" and s.asaas_webhook_token == "tok"


def test_cliente_asaas_separado_por_ambiente(db, api_asaas, monkeypatch):
    db.collection("contas").document("u1").set({"asaas_cliente": "cus_sandbox"}, merge=True)
    assert pg._cliente_asaas(CONTA, {"asaas_cliente": "cus_sandbox"}, "Ana Souza", CPF) == "cus_sandbox"
    monkeypatch.setattr(get_settings(), "asaas_url", "https://api.asaas.com/v3")
    novo = pg._cliente_asaas(CONTA, {"asaas_cliente": "cus_sandbox"}, "Ana Souza", CPF)
    assert novo != "cus_sandbox"
    assert db.collection("contas").document("u1").get().to_dict()["asaas_clientes"]["producao"] == novo
