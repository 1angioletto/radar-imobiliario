from fastapi import APIRouter, HTTPException

from ..schemas import PerguntaIA, RespostaIA
from ..services import vertex

router = APIRouter(prefix="/api/ia", tags=["ia"])


@router.post("", response_model=RespostaIA)
def perguntar(payload: PerguntaIA):
    if not payload.pergunta.strip():
        raise HTTPException(status_code=422, detail="Pergunta vazia.")
    resposta, modelo = vertex.perguntar(payload.pergunta, payload.filtros)
    return {"resposta": resposta, "modelo": modelo}
