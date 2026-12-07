"""Pagamentos com o Asaas: checkout (assinatura mensal ou avulso) e webhooks.

Fluxo:
1. `checkout` cria (ou reaproveita) o cliente no Asaas e um pedido em
   `pedidos/{id}`; gera a cobrança avulsa ou a assinatura mensal com
   `billingType=UNDEFINED` (o cliente escolhe Pix, boleto ou cartão na página
   do Asaas) e devolve o link da fatura (`invoiceUrl`).
2. O Asaas avisa por webhook (PAYMENT_CONFIRMED / PAYMENT_RECEIVED). Conferimos
   o pagamento direto na API do Asaas e estendemos a validade do plano.
   Cada pagamento é creditado uma única vez (`pagamentos_creditados/{payment_id}`),
   mesmo que o webhook chegue repetido ou que CONFIRMED e RECEIVED cheguem os dois.

Coleções no Firestore: pedidos/{id}, pagamentos_creditados/{payment_id};
em contas/{uid}: asaas_cliente e assinatura {id, pedido, plano_id, status}.
"""
import logging
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import requests

from ..auth import Conta, _db
from ..config import get_settings
from . import contas

logger = logging.getLogger(__name__)

FORMAS = ("mensal", "avulso")
PAGO = {"CONFIRMED", "RECEIVED", "RECEIVED_IN_CASH"}
EVENTOS_PAGO = {"PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"}
EVENTOS_ESTORNO = {"PAYMENT_REFUNDED", "PAYMENT_PARTIALLY_REFUNDED", "PAYMENT_CHARGEBACK_REQUESTED", "PAYMENT_CHARGEBACK_DISPUTE"}
EVENTOS_ASSINATURA_FIM = {"SUBSCRIPTION_DELETED", "SUBSCRIPTION_INACTIVATED"}


class PagamentoIndisponivel(Exception):
    """Asaas não configurado ou fora do ar."""


class ErroPagamento(ValueError):
    """Erro que pode ser mostrado ao cliente."""


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── Cliente HTTP do Asaas ───────────────────────────────────────────────────
def asaas(metodo: str, caminho: str, **kw) -> dict:
    s = get_settings()
    if not s.asaas_api_key:
        raise PagamentoIndisponivel("Pagamentos ainda não configurados.")
    try:
        resp = requests.request(
            metodo,
            f"{s.asaas_url.rstrip('/')}{caminho}",
            headers={"access_token": s.asaas_api_key, "User-Agent": "RadarImobiliario/1.0", "Content-Type": "application/json"},
            timeout=20,
            **kw,
        )
    except requests.RequestException as e:
        raise PagamentoIndisponivel("Não foi possível falar com o sistema de pagamentos. Tente de novo.") from e
    if resp.status_code >= 500:
        raise PagamentoIndisponivel("O sistema de pagamentos está instável. Tente de novo em instantes.")
    dados = resp.json() if resp.content else {}
    if resp.status_code >= 400:
        erros = dados.get("errors") or [{}]
        logger.warning("Asaas %s %s → %s %s", metodo, caminho, resp.status_code, erros)
        raise ErroPagamento(erros[0].get("description") or "Pagamento recusado pelo sistema de pagamentos.")
    return dados


# ─── Validações ──────────────────────────────────────────────────────────────
def _digitos(v: str) -> str:
    return re.sub(r"\D", "", v or "")


def cpf_cnpj_valido(doc: str) -> bool:
    """Confere os dígitos verificadores de CPF (11) ou CNPJ (14)."""
    d = _digitos(doc)
    if len(d) == 11 and len(set(d)) > 1:
        for n in (9, 10):
            soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
            if (soma * 10 % 11) % 10 != int(d[n]):
                return False
        return True
    if len(d) == 14 and len(set(d)) > 1:
        pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        for n in (12, 13):
            p = pesos if n == 12 else [6, *pesos]
            r = sum(int(d[i]) * p[i] for i in range(n)) % 11
            if (0 if r < 2 else 11 - r) != int(d[n]):
                return False
        return True
    return False


# ─── Checkout ────────────────────────────────────────────────────────────────
def _cliente_asaas(conta: Conta, dados_conta: dict, nome: str, cpf_cnpj: str) -> str:
    if dados_conta.get("asaas_cliente"):
        return dados_conta["asaas_cliente"]
    achados = asaas("GET", "/customers", params={"externalReference": conta.uid, "limit": 1}).get("data") or []
    if achados:
        cliente_id = achados[0]["id"]
    else:
        cliente_id = asaas("POST", "/customers", json={
            "name": nome, "cpfCnpj": cpf_cnpj, "email": conta.email, "externalReference": conta.uid,
        })["id"]
    _db().collection("contas").document(conta.uid).set({"asaas_cliente": cliente_id}, merge=True)
    return cliente_id


def checkout(conta: Conta, plano_id: str, cidades: list[str], forma: str, nome: str, cpf_cnpj: str) -> dict:
    """Cria o pedido e a cobrança; devolve {pedido, url} da fatura do Asaas."""
    if forma not in FORMAS:
        raise ErroPagamento("Forma de pagamento inválida.")
    nome = (nome or "").strip()[:100]
    if len(nome) < 3:
        raise ErroPagamento("Informe o nome completo ou a razão social.")
    if not cpf_cnpj_valido(cpf_cnpj):
        raise ErroPagamento("CPF ou CNPJ inválido.")
    plano = contas.obter_plano(plano_id)
    if not plano.get("ativo", True) or int(plano.get("preco_centavos") or 0) <= 0:
        raise ErroPagamento("Este plano ainda não está à venda.")
    contas.dados_de_plano(plano_id, cidades)  # valida o limite de cidades

    db = _db()
    dados_conta = (db.collection("contas").document(conta.uid).get().to_dict()) or {}
    assinatura = dados_conta.get("assinatura") or {}
    if forma == "mensal" and assinatura.get("status") == "ativa":
        raise ErroPagamento("Você já tem uma assinatura ativa. Cancele a atual para trocar de plano.")

    if forma == "mensal" and assinatura.get("status") == "aguardando" and assinatura.get("id"):
        # tentativa anterior abandonada antes de pagar: não deixa duas assinaturas abertas
        try:
            asaas("DELETE", f"/subscriptions/{assinatura['id']}")
        except ErroPagamento:
            logger.warning("Não consegui remover a assinatura pendente %s", assinatura["id"])
    cliente = _cliente_asaas(conta, dados_conta, nome, _digitos(cpf_cnpj))
    valor = round(int(plano["preco_centavos"]) / 100, 2)
    pedido_id = uuid.uuid4().hex
    descricao = f"Radar Imobiliário · plano {plano['nome']}" + (" (mensal)" if forma == "mensal" else f" ({plano['dias']} dias)")
    pedido = {
        "uid": conta.uid, "email": conta.email, "plano_id": plano_id, "cidades": cidades, "forma": forma,
        "valor_centavos": int(plano["preco_centavos"]), "status": "aguardando", "criado_em": _agora(),
    }
    ref = db.collection("pedidos").document(pedido_id)
    ref.set(pedido)

    if forma == "avulso":
        pagamento = asaas("POST", "/payments", json={
            "customer": cliente, "billingType": "UNDEFINED", "value": valor, "description": descricao,
            "dueDate": (date.today() + timedelta(days=get_settings().asaas_dias_vencimento)).isoformat(),
            "externalReference": pedido_id,
        })
        ref.set({"asaas_pagamento": pagamento["id"]}, merge=True)
        url = pagamento["invoiceUrl"]
    else:
        sub = asaas("POST", "/subscriptions", json={
            "customer": cliente, "billingType": "UNDEFINED", "value": valor, "cycle": "MONTHLY",
            "nextDueDate": date.today().isoformat(), "description": descricao, "externalReference": pedido_id,
        })
        ref.set({"asaas_assinatura": sub["id"]}, merge=True)
        db.collection("contas").document(conta.uid).set({"assinatura": {
            "id": sub["id"], "pedido": pedido_id, "plano_id": plano_id, "status": "aguardando", "desde": _agora(),
        }}, merge=True)
        cobrancas = asaas("GET", f"/subscriptions/{sub['id']}/payments", params={"limit": 1}).get("data") or []
        if not cobrancas:
            raise PagamentoIndisponivel("A assinatura foi criada, mas a 1ª cobrança ainda não saiu. Tente de novo em instantes.")
        url = cobrancas[0]["invoiceUrl"]
    logger.info("Checkout %s %s %s: pedido %s", conta.email, plano_id, forma, pedido_id)
    return {"pedido": pedido_id, "url": url}


def cancelar_assinatura(uid: str) -> dict:
    db = _db()
    dados = db.collection("contas").document(uid).get().to_dict() or {}
    assinatura = dados.get("assinatura") or {}
    if not assinatura.get("id") or assinatura.get("status") == "cancelada":
        raise ErroPagamento("Você não tem uma assinatura ativa.")
    asaas("DELETE", f"/subscriptions/{assinatura['id']}")
    assinatura = {**assinatura, "status": "cancelada", "cancelada_em": _agora()}
    db.collection("contas").document(uid).set({"assinatura": assinatura}, merge=True)
    return assinatura


# ─── Webhook ─────────────────────────────────────────────────────────────────
def _pedido_do_pagamento(pagamento: dict) -> Optional[tuple[str, dict]]:
    db = _db()
    ref = pagamento.get("externalReference")
    if ref:
        snap = db.collection("pedidos").document(ref).get()
        if snap.exists:
            return snap.id, snap.to_dict()
    sub = pagamento.get("subscription")
    if sub:  # cobranças de assinatura: ligadas pelo id da assinatura
        for snap in db.collection("pedidos").where("asaas_assinatura", "==", sub).limit(1).stream():
            return snap.id, snap.to_dict()
    return None


def _nova_validade(validade_atual: Optional[str], dias: int) -> str:
    """Soma os dias a partir do fim do período atual (se ainda vale) ou de hoje."""
    base = date.today()
    if validade_atual:
        try:
            base = max(base, date.fromisoformat(str(validade_atual)[:10]))
        except ValueError:
            pass
    return (base + timedelta(days=dias)).isoformat()


def creditar(pedido_id: str, pedido: dict, pagamento: dict) -> bool:
    """Libera/estende o plano do pedido. False se o pagamento já tinha sido creditado."""
    db = _db()
    marca = db.collection("pagamentos_creditados").document(pagamento["id"])
    try:
        marca.create({"pedido": pedido_id, "uid": pedido["uid"], "valor": pagamento.get("value"), "em": _agora()})
    except Exception as e:  # noqa: BLE001 — AlreadyExists: webhook repetido ou CONFIRMED + RECEIVED
        if type(e).__name__ == "AlreadyExists" or "already exists" in str(e).lower():
            return False
        raise
    try:
        plano = contas.obter_plano(pedido["plano_id"])
        ref_conta = db.collection("contas").document(pedido["uid"])
        atual = ref_conta.get().to_dict() or {}
        # cobrança mensal cobre 1 mês; avulso usa a duração do plano
        dias = 31 if pedido["forma"] == "mensal" else int(plano.get("dias") or 30)
        mesmo_plano = atual.get("plano_id") == pedido["plano_id"]
        novo = {
            "plano": plano["nome"], "plano_id": pedido["plano_id"], "modulos": plano["modulos"],
            "cidades": pedido.get("cidades") if plano.get("max_cidades") else [],
            "validade": _nova_validade(atual.get("validade") if mesmo_plano else None, dias),
            "ativo": True, "atualizado_em": _agora(), "atualizado_por": "asaas",
        }
        if pedido["forma"] == "mensal":
            novo["assinatura"] = {**(atual.get("assinatura") or {}), "status": "ativa", "ultimo_pagamento": _agora()}
        ref_conta.set(novo, merge=True)
        db.collection("pedidos").document(pedido_id).set(
            {"status": "pago", "pago_em": _agora(), "ultimo_pagamento": pagamento["id"]}, merge=True)
        logger.info("Plano %s liberado para %s até %s", pedido["plano_id"], pedido.get("email"), novo["validade"])
        return True
    except Exception:
        marca.delete()  # deixa o Asaas reenviar
        raise


def processar_webhook(evento: dict) -> str:
    """Trata um evento do Asaas. Devolve um resumo (para log/teste)."""
    tipo = evento.get("event", "")
    if tipo in EVENTOS_PAGO:
        pagamento = evento.get("payment") or {}
        if not pagamento.get("id"):
            return "ignorado: sem pagamento"
        encontrado = _pedido_do_pagamento(pagamento)
        if not encontrado:
            logger.warning("Pagamento %s sem pedido no Radar", pagamento["id"])
            return "ignorado: pedido não encontrado"
        pedido_id, pedido = encontrado
        # confere na fonte (não confia só no corpo do webhook)
        real = asaas("GET", f"/payments/{pagamento['id']}")
        if real.get("status") not in PAGO:
            return f"ignorado: status {real.get('status')}"
        if round(float(real.get("value") or 0) * 100) < int(pedido["valor_centavos"]):
            logger.error("Pagamento %s com valor menor que o pedido %s", pagamento["id"], pedido_id)
            return "ignorado: valor menor que o pedido"
        return "creditado" if creditar(pedido_id, pedido, real) else "já creditado"

    if tipo in EVENTOS_ESTORNO:
        pagamento = evento.get("payment") or {}
        encontrado = _pedido_do_pagamento(pagamento)
        if encontrado:
            _db().collection("pedidos").document(encontrado[0]).set(
                {"status": "estornado", "estorno_evento": tipo, "estorno_em": _agora()}, merge=True)
        logger.warning("Estorno/chargeback %s no pagamento %s: revisar acesso no /admin", tipo, pagamento.get("id"))
        return "estorno registrado"

    if tipo in EVENTOS_ASSINATURA_FIM:
        sub = (evento.get("subscription") or {}).get("id")
        for snap in _db().collection("pedidos").where("asaas_assinatura", "==", sub).limit(1).stream():
            ref = _db().collection("contas").document(snap.to_dict()["uid"])
            atual = (ref.get().to_dict() or {}).get("assinatura") or {}
            if atual.get("id") == sub:
                ref.set({"assinatura": {**atual, "status": "cancelada", "cancelada_em": _agora()}}, merge=True)
        return "assinatura encerrada"
    return "ignorado"
