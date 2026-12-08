from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import CONTA_LIVRE, SEGMENTOS, Conta, conta_atual, definir_segmento

router = APIRouter(prefix="/api/conta", tags=["conta"])


class EscolhaSegmento(BaseModel):
    segmento: str
    origem: dict | None = None  # utm_* do link de campanha (opcional)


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
def escolher_segmento(escolha: EscolhaSegmento, conta: Conta = Depends(conta_atual)):
    """1ª escolha do perfil; no teste grátis libera os módulos correspondentes."""
    if conta is CONTA_LIVRE:  # modo sem login (dev)
        return _resposta(conta)
    return _resposta(definir_segmento(conta.uid, escolha.segmento, escolha.origem))
