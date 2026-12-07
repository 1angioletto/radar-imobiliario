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

O cliente monta o plano: módulos × cidades + usuários (services/precos.py);
o preço é sempre calculado aqui no servidor.

Coleções no Firestore: pedidos/{id}, pagamentos_creditados/{payment_id};
em contas/{uid}: asaas_clientes {sandbox|producao: id}, plano_chave, usuarios e assinatura {id, pedido, plano, status}.
"""
import logging
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import requests

from ..auth import Conta, _db
from ..config import get_settings
from . import precos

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
        logger.error("Asaas %s %s falhou: %s", metodo, caminho, type(e).__name__)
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
def ambiente_asaas() -> str:
    return "sandbox" if "sandbox" in get_settings().asaas_url else "producao"


def _cliente_asaas(conta: Conta, dados_conta: dict, nome: str, cpf_cnpj: str) -> str:
    # o id do cliente só vale no ambiente em que foi criado (sandbox ≠ produção)
    amb = ambiente_asaas()
    salvo = (dados_conta.get("asaas_clientes") or {}).get(amb)
    if not salvo and amb == "sandbox":
        salvo = dados_conta.get("asaas_cliente")  # formato antigo (só existiu no sandbox)
    if salvo:
        return salvo
    achados = asaas("GET", "/customers", params={"externalReference": conta.uid, "limit": 1}).get("data") or []
    if achados:
        cliente_id = achados[0]["id"]
    else:
        cliente_id = asaas("POST", "/customers", json={
            "name": nome, "cpfCnpj": cpf_cnpj, "email": conta.email, "externalReference": conta.uid,
        })["id"]
    _db().collection("contas").document(conta.uid).set({"asaas_clientes": {amb: cliente_id}}, merge=True)
    return cliente_id


def cidades_disponiveis() -> set[str]:
    from . import bigquery as bq  # import tardio: testes não precisam do BigQuery

    return set(bq.obter_facets("venda")["cidades"]) | set(bq.obter_facets("aluguel")["cidades"])


# versão dos Termos de uso / Política de privacidade (mudou o texto? mude aqui e no site: lib/empresa.ts)
TERMOS_VERSAO = "2026-12-07"


def checkout(conta: Conta, modulos: list[str], cidades: list[str], usuarios: int, forma: str,
             nome: str, cpf_cnpj: str, aceite_termos: bool = False) -> dict:
    """Calcula o preço, cria o pedido e a cobrança; devolve {pedido, url, cotacao}."""
    if not aceite_termos:
        raise ErroPagamento("Para continuar, aceite os Termos de uso e a Política de privacidade.")
    if conta.titular:
        raise ErroPagamento("Seu acesso é pela equipe da sua imobiliária. Fale com o responsável pela conta.")
    if forma not in FORMAS:
        raise ErroPagamento("Forma de pagamento inválida.")
    nome = (nome or "").strip()[:100]
    if len(nome) < 3:
        raise ErroPagamento("Informe o nome completo ou a razão social.")
    if not cpf_cnpj_valido(cpf_cnpj):
        raise ErroPagamento("CPF ou CNPJ inválido.")
    modulos, cidades, usuarios = precos.normalizar(modulos, cidades, usuarios)
    desconhecidas = set(cidades) - cidades_disponiveis()
    if desconhecidas:
        raise ErroPagamento(f"Cidade não atendida: {', '.join(sorted(desconhecidas))}.")
    tabela = precos.obter_tabela()
    try:
        cotacao = precos.cotar(tabela, modulos, len(cidades), usuarios)
    except ValueError as e:
        raise ErroPagamento(str(e)) from e

    db = _db()
    dados_conta = (db.collection("contas").document(conta.uid).get().to_dict()) or {}
    assinatura = dados_conta.get("assinatura") or {}
    if forma == "mensal" and assinatura.get("status") == "ativa":
        raise ErroPagamento("Você já tem uma assinatura ativa. Cancele a atual para mudar o plano.")
    if forma == "mensal" and assinatura.get("status") == "aguardando" and assinatura.get("id"):
        # tentativa anterior abandonada antes de pagar: não deixa duas assinaturas abertas
        try:
            asaas("DELETE", f"/subscriptions/{assinatura['id']}")
        except ErroPagamento:
            logger.warning("Não consegui remover a assinatura pendente %s", assinatura["id"])

    cliente = _cliente_asaas(conta, dados_conta, nome, _digitos(cpf_cnpj))
    valor = round(cotacao["total"] / 100, 2)
    dias = 31 if forma == "mensal" else int(tabela["dias_avulso"])
    nome_plano = precos.nome_plano(modulos, len(cidades), usuarios)
    descricao = f"Radar Imobiliário · {nome_plano} · {', '.join(cidades)}" + (" (mensal)" if forma == "mensal" else f" ({dias} dias)")
    pedido_id = uuid.uuid4().hex
    pedido = {
        "uid": conta.uid, "email": conta.email, "modulos": modulos, "cidades": cidades, "usuarios": usuarios,
        "forma": forma, "dias": dias, "nome_plano": nome_plano, "cotacao": cotacao,
        "valor_centavos": cotacao["total"], "status": "aguardando", "criado_em": _agora(),
        "termos_aceitos": {"versao": TERMOS_VERSAO, "em": _agora()},
    }
    ref = db.collection("pedidos").document(pedido_id)
    ref.set(pedido)

    if forma == "avulso":
        pagamento = asaas("POST", "/payments", json={
            "customer": cliente, "billingType": "UNDEFINED", "value": valor, "description": descricao[:500],
            "dueDate": (date.today() + timedelta(days=get_settings().asaas_dias_vencimento)).isoformat(),
            "externalReference": pedido_id,
        })
        ref.set({"asaas_pagamento": pagamento["id"]}, merge=True)
        url = pagamento["invoiceUrl"]
    else:
        sub = asaas("POST", "/subscriptions", json={
            "customer": cliente, "billingType": "UNDEFINED", "value": valor, "cycle": "MONTHLY",
            "nextDueDate": date.today().isoformat(), "description": descricao[:500], "externalReference": pedido_id,
        })
        ref.set({"asaas_assinatura": sub["id"]}, merge=True)
        db.collection("contas").document(conta.uid).set({"assinatura": {
            "id": sub["id"], "pedido": pedido_id, "plano": nome_plano, "status": "aguardando", "desde": _agora(),
        }}, merge=True)
        cobrancas = asaas("GET", f"/subscriptions/{sub['id']}/payments", params={"limit": 1}).get("data") or []
        if not cobrancas:
            raise PagamentoIndisponivel("A assinatura foi criada, mas a 1ª cobrança ainda não saiu. Tente de novo em instantes.")
        url = cobrancas[0]["invoiceUrl"]
    logger.info("Checkout %s %s %s: pedido %s (%s centavos)", conta.email, nome_plano, forma, pedido_id, cotacao["total"])
    return {"pedido": pedido_id, "url": url, "cotacao": cotacao}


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
        ref_conta = db.collection("contas").document(pedido["uid"])
        atual = ref_conta.get().to_dict() or {}
        chave = precos.chave_plano(pedido["modulos"], pedido["cidades"], pedido["usuarios"])
        mesmo_plano = atual.get("plano_chave") == chave
        novo = {
            "plano": pedido["nome_plano"], "plano_id": "sob_medida", "plano_chave": chave,
            "modulos": pedido["modulos"], "cidades": pedido["cidades"], "usuarios": pedido["usuarios"],
            "validade": _nova_validade(atual.get("validade") if mesmo_plano else None, int(pedido["dias"])),
            "ativo": True, "atualizado_em": _agora(), "atualizado_por": "asaas",
        }
        if pedido["forma"] == "mensal":
            novo["assinatura"] = {**(atual.get("assinatura") or {}), "status": "ativa", "ultimo_pagamento": _agora()}
        ref_conta.set(novo, merge=True)
        db.collection("pedidos").document(pedido_id).set(
            {"status": "pago", "pago_em": _agora(), "ultimo_pagamento": pagamento["id"]}, merge=True)
        logger.info("Plano %s liberado para %s até %s", pedido["nome_plano"], pedido.get("email"), novo["validade"])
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
