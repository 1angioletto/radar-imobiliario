"""Equipe do titular (imobiliária): listar, convidar e remover usuários."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import Conta, conta_atual
from ..services import equipe

router = APIRouter(prefix="/api/equipe", tags=["equipe"])


class Convite(BaseModel):
    email: str = Field(max_length=200)


def _titular(conta: Conta = Depends(conta_atual)) -> Conta:
    if conta.titular:
        raise HTTPException(status_code=403, detail="Só o responsável pela conta gerencia a equipe.")
    return conta


@router.get("")
def listar(conta: Conta = Depends(_titular)):
    return equipe.listar(conta)


@router.post("")
def convidar(convite: Convite, conta: Conta = Depends(_titular)):
    try:
        return equipe.convidar(conta, convite.email)
    except equipe.ErroEquipe as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.delete("/{email}")
def remover(email: str, conta: Conta = Depends(_titular)):
    try:
        equipe.remover(conta, email)
    except equipe.ErroEquipe as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"ok": True}
