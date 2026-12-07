"""Painel de administração: usuários, convites, catálogo de planos e resumo.

Tudo exige papel "admin" (checado no servidor a cada requisição).
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..auth import Conta, exigir_admin
from ..services import bigquery as bq
from ..services import contas, precos

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(exigir_admin)])


class EdicaoConta(BaseModel):
    plano: Optional[str] = None
    modulos: Optional[list[str]] = None
    cidades: Optional[list[str]] = None
    validade: Optional[str] = Field(default=None, description="AAAA-MM-DD; vazio = sem vencimento")
    sem_vencimento: bool = False
    ativo: Optional[bool] = None
    papel: Optional[str] = None
    segmento: Optional[str] = None
    usuarios: Optional[int] = Field(default=None, ge=1, le=500)


class TabelaPrecos(BaseModel):
    modulos: dict[str, int]
    desconto_pacote_pct: int = 15
    usuarios_incluidos: int = 1
    preco_usuario_extra: int = 0
    max_cidades: int = 10
    max_usuarios: int = 30
    dias_avulso: int = 30


class AplicarPlano(BaseModel):
    plano_id: str
    cidades: list[str] = Field(default_factory=list)
    dias: Optional[int] = None


class NovoConvite(AplicarPlano):
    email: str


class Plano(BaseModel):
    nome: str
    modulos: list[str]
    max_cidades: int = 0
    dias: int = 30
    preco_centavos: int = 0
    descricao: str = ""
    ativo: bool = True
    ordem: int = 99


def _erro(e: Exception):
    raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/resumo")
def resumo():
    return contas.resumo()


@router.get("/usuarios")
def usuarios(
    busca: str = Query(default="", max_length=120),
    segmento: str = Query(default="", max_length=20, description="id do segmento, 'sem' ou vazio = todos"),
):
    return contas.listar_usuarios(busca, segmento)


@router.patch("/usuarios/{uid}")
def editar_usuario(uid: str, edicao: EdicaoConta, admin: Conta = Depends(exigir_admin)):
    dados = edicao.model_dump(exclude_none=True, exclude={"sem_vencimento"})
    if edicao.sem_vencimento:
        dados["validade"] = None
    if uid == admin.uid and (dados.get("papel") == "cliente" or dados.get("ativo") is False):
        raise HTTPException(status_code=422, detail="Você não pode remover o próprio acesso de administrador.")
    try:
        return contas.atualizar_conta(uid, dados, por=admin.email)
    except ValueError as e:
        _erro(e)


@router.post("/usuarios/{uid}/plano")
def aplicar_plano(uid: str, pedido: AplicarPlano, admin: Conta = Depends(exigir_admin)):
    try:
        dados = contas.dados_de_plano(pedido.plano_id, pedido.cidades, pedido.dias)
        return contas.atualizar_conta(uid, {**dados, "ativo": True}, por=admin.email)
    except ValueError as e:
        _erro(e)


@router.get("/convites")
def convites():
    return contas.listar_convites()


@router.post("/convites")
def novo_convite(pedido: NovoConvite, admin: Conta = Depends(exigir_admin)):
    if "@" not in pedido.email:
        raise HTTPException(status_code=422, detail="E-mail inválido.")
    try:
        dados = contas.dados_de_plano(pedido.plano_id, pedido.cidades, pedido.dias)
        destino, registro = contas.liberar_email(pedido.email, dados, por=admin.email)
        return {"destino": destino, **registro}
    except ValueError as e:
        _erro(e)


@router.delete("/convites/{email}")
def remover_convite(email: str):
    contas.remover_convite(email)
    return {"ok": True}


@router.get("/planos")
def planos():
    return contas.listar_planos()


@router.put("/planos/{pid}")
def salvar_plano(pid: str, plano: Plano):
    if not pid.replace("-", "").replace("_", "").isalnum():
        raise HTTPException(status_code=422, detail="Identificador do plano: só letras, números, - e _.")
    try:
        return contas.salvar_plano(pid.lower(), plano.model_dump())
    except ValueError as e:
        _erro(e)


@router.get("/precos")
def obter_precos():
    return precos.obter_tabela()


@router.put("/precos")
def salvar_precos(tabela: TabelaPrecos):
    return precos.salvar_tabela(tabela.model_dump())


@router.get("/cidades")
def cidades():
    """Cidades disponíveis nos dados (para escolher nos planos)."""
    todas = set(bq.obter_facets("venda")["cidades"]) | set(bq.obter_facets("aluguel")["cidades"])
    return sorted(todas)
