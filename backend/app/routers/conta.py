from fastapi import APIRouter, Depends

from ..auth import Conta, conta_atual

router = APIRouter(prefix="/api/conta", tags=["conta"])


@router.get("")
def minha_conta(conta: Conta = Depends(conta_atual)):
    """Plano do usuário logado (o site usa para cadeados e menu)."""
    return {
        "email": conta.email,
        "plano": conta.plano,
        "modulos": conta.modulos,
        "cidades": conta.cidades,
        "validade": conta.validade.isoformat() if conta.validade else None,
        "vencida": conta.vencida,
        "papel": conta.papel,
    }
