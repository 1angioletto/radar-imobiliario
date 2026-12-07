"""Dependências compartilhadas dos endpoints."""
from typing import Literal, Optional

from fastapi import Query

from .schemas import Filtros


def filtros_query(
    modulo: Literal["venda", "aluguel"] = Query(default="venda"),
    cidades: list[str] = Query(default=[]),
    bairros: list[str] = Query(default=[]),
    tipos: list[str] = Query(default=[]),
    classificacoes: list[str] = Query(default=[]),
    score_min: float = Query(default=0, ge=0, le=100),
    desconto_min: float = Query(default=0, ge=0, le=100),
    busca: Optional[str] = Query(default=None, max_length=120),
) -> Filtros:
    return Filtros(
        modulo=modulo,
        cidades=cidades,
        bairros=bairros,
        tipos=tipos,
        classificacoes=classificacoes,
        score_min=score_min,
        desconto_min=desconto_min,
        busca=busca,
    )
