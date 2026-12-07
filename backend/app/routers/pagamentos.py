"""Planos à venda (público), checkout, assinatura e webhook do Asaas."""
import hmac
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from ..auth import Conta, conta_atual
from ..config import get_settings
from ..services import bigquery as bq
from ..services import contas
from ..services import pagamentos as pg

logger = logging.getLogger(__name__)
router = APIRouter(tags=["pagamentos"])

CAMPOS_PUBLICOS = ("id", "nome", "modulos", "max_cidades", "dias", "preco_centavos", "descricao")


class Checkout(BaseModel):
    plano_id: str = Field(max_length=40)
    cidades: list[str] = Field(default_factory=list, max_length=20)
    forma: str = Field(description="mensal | avulso")
    nome: str = Field(max_length=100)
    cpf_cnpj: str = Field(max_length=20)


def _traduzir(e: Exception):
    if isinstance(e, pg.PagamentoIndisponivel):
        raise HTTPException(status_code=503, detail=str(e)) from e
    raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/api/planos")
def planos_publicos():
    """Catálogo para a página de vendas (só planos ativos)."""
    return [{k: p.get(k) for k in CAMPOS_PUBLICOS} for p in contas.listar_planos(incluir_inativos=False)]


@router.get("/api/pagamentos/cidades")
def cidades(conta: Conta = Depends(conta_atual)):
    """Cidades disponíveis para escolher no plano."""
    return sorted(set(bq.obter_facets("venda")["cidades"]) | set(bq.obter_facets("aluguel")["cidades"]))


@router.post("/api/pagamentos/checkout")
def checkout(pedido: Checkout, conta: Conta = Depends(conta_atual)):
    try:
        return pg.checkout(conta, pedido.plano_id, pedido.cidades, pedido.forma, pedido.nome, pedido.cpf_cnpj)
    except (pg.PagamentoIndisponivel, ValueError) as e:
        _traduzir(e)


@router.post("/api/pagamentos/assinatura/cancelar")
def cancelar(conta: Conta = Depends(conta_atual)):
    """Cancela a renovação; o acesso continua até o fim do período pago."""
    try:
        return pg.cancelar_assinatura(conta.uid)
    except (pg.PagamentoIndisponivel, ValueError) as e:
        _traduzir(e)


@router.post("/api/pagamentos/webhook", include_in_schema=False)
async def webhook(request: Request, asaas_access_token: str = Header(default="")):
    esperado = get_settings().asaas_webhook_token
    if not esperado:
        raise HTTPException(status_code=503, detail="Webhook não configurado.")
    if not hmac.compare_digest(asaas_access_token.encode(), esperado.encode()):
        raise HTTPException(status_code=401, detail="Token inválido.")
    evento = await request.json()
    # erro aqui → 500 → o Asaas reenvia; o crédito é idempotente por pagamento
    resultado = await run_in_threadpool(pg.processar_webhook, evento)
    logger.info("Webhook Asaas %s (%s): %s", evento.get("event"), evento.get("id"), resultado)
    return {"ok": True, "resultado": resultado}
