from fastapi import APIRouter, BackgroundTasks, Depends, Request
from pydantic import BaseModel

from ..auth import CONTA_LIVRE, SEGMENTOS, Conta, conta_atual, definir_segmento
from ..services import meta_capi

router = APIRouter(prefix="/api/conta", tags=["conta"])


class EscolhaSegmento(BaseModel):
    segmento: str
    origem: dict | None = None  # utm_* do link de campanha (opcional)
    # medição de anúncios: consentimento de cookies, cookies _fbp/_fbc e a URL (opcional)
    rastreio: dict | None = None


def _ip(request: Request) -> str | None:
    # no Cloud Run o IP do visitante é o 1º do X-Forwarded-For
    encaminhado = request.headers.get("x-forwarded-for", "")
    return encaminhado.split(",")[0].strip() or (request.client.host if request.client else None)


def _resposta(conta: Conta) -> dict:
    return {
        "email": conta.email,
        "plano": conta.plano,
        "modulos": conta.modulos,
        "cidades": conta.cidades,
        "validade": conta.validade.isoformat() if conta.validade else None,
        "vencida": conta.vencida,
        "papel": conta.papel,
        "segmento": conta.segmento,
        "usuarios": conta.usuarios,
        "membro_de_equipe": conta.titular is not None,
        "assinatura": (
            {k: conta.assinatura.get(k) for k in ("status", "plano", "ultimo_pagamento")} if conta.assinatura else None
        ),
    }


@router.get("")
def minha_conta(conta: Conta = Depends(conta_atual)):
    """Plano do usuário logado (o site usa para cadeados e menu)."""
    return _resposta(conta)


@router.get("/segmentos")
def segmentos():
    """Opções de perfil do cadastro (id, rótulo e módulos do teste grátis)."""
    return [{"id": k, "rotulo": v["rotulo"], "teste": v["teste"]} for k, v in SEGMENTOS.items()]


@router.post("/segmento")
def escolher_segmento(
    escolha: EscolhaSegmento,
    request: Request,
    tarefas: BackgroundTasks,
    conta: Conta = Depends(conta_atual),
):
    """1ª escolha do perfil (fim do cadastro); no teste grátis libera os módulos correspondentes."""
    if conta is CONTA_LIVRE:  # modo sem login (dev)
        return _resposta(conta)
    nova = definir_segmento(conta.uid, escolha.segmento, escolha.origem)
    if escolha.rastreio:  # só envia com consentimento (checado em meta_capi)
        tarefas.add_task(
            meta_capi.enviar_cadastro, conta.uid, conta.email, escolha.rastreio, _ip(request),
            request.headers.get("user-agent"),
        )
    return _resposta(nova)
