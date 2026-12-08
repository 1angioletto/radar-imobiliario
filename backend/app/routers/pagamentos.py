"""Planos à venda (público), checkout, assinatura e webhook do Asaas."""
import hmac
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from ..auth import Conta, conta_atual
from ..config import get_settings
from ..services import pagamentos as pg
from ..services import precos

logger = logging.getLogger(__name__)
router = APIRouter(tags=["pagamentos"])

class Checkout(BaseModel):
    modulos: list[str] = Field(max_length=2, description="aluguel e/ou venda")
    cidades: list[str] = Field(max_length=100)
    usuarios: int = Field(default=1, ge=1, le=500)
    forma: str = Field(description="mensal | avulso")
    nome: str = Field(max_length=100)
    cpf_cnpj: str = Field(max_length=20)
    aceite_termos: bool = Field(default=False, description="aceitou os Termos de uso e a Política de privacidade")


def _traduzir(e: Exception):
    if isinstance(e, pg.PagamentoIndisponivel):
        raise HTTPException(status_code=503, detail=str(e)) from e
    raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/api/precos")
def tabela_de_precos():
    """Tabela pública (página de vendas e simulador): preço por cidade, pacote e usuários."""
    return precos.publico()


@router.get("/api/precos/cidades")
def cidades():
    """Cidades atendidas (para montar o plano)."""
    return sorted(pg.cidades_disponiveis())


@router.post("/api/pagamentos/checkout")
def checkout(pedido: Checkout, conta: Conta = Depends(conta_atual)):
    try:
        return pg.checkout(conta, pedido.modulos, pedido.cidades, pedido.usuarios, pedido.forma, pedido.nome, pedido.cpf_cnpj,
                           aceite_termos=pedido.aceite_termos)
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
