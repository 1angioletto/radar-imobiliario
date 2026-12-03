"""Dependências compartilhadas dos endpoints."""
from typing import Optional

from fastapi import Query

from .schemas import Filtros


def filtros_query(
    cidades: list[str] = Query(default=[]),
    bairros: list[str] = Query(default=[]),
    tipos: list[str] = Query(default=[]),
    classificacoes: list[str] = Query(default=[]),
    score_min: float = Query(default=0, ge=0, le=100),
    desconto_min: float = Query(default=0, ge=0, le=100),
    busca: Optional[str] = Query(default=None, max_length=120),
) -> Filtros:
    return Filtros(
        cidades=cidades,
        bairros=bairros,
        tipos=tipos,
        classificacoes=classificacoes,
        score_min=score_min,
        desconto_min=desconto_min,
        busca=busca,
    )
