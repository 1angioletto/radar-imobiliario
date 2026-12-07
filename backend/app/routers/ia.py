from fastapi import APIRouter, Depends, HTTPException

from ..auth import Conta, autorizar, exigir_plano_valido
from ..schemas import PerguntaIA, RespostaIA
from ..services import vertex

router = APIRouter(prefix="/api/ia", tags=["ia"])


@router.post("", response_model=RespostaIA)
def perguntar(payload: PerguntaIA, conta: Conta = Depends(exigir_plano_valido)):
    if not payload.pergunta.strip():
        raise HTTPException(status_code=422, detail="Pergunta vazia.")
    filtros = autorizar(payload.filtros, conta)
    resposta, modelo = vertex.perguntar(payload.pergunta, filtros)
    return {"resposta": resposta, "modelo": modelo}
