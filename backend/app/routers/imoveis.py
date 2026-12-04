from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import get_settings
from ..deps import filtros_query
from ..schemas import Facets, Filtros, ImovelDetalhe, PaginaImoveis, PontoMapa
from ..services import bigquery as bq

router = APIRouter(prefix="/api/imoveis", tags=["imoveis"])
_settings = get_settings()


@router.get("", response_model=PaginaImoveis)
def listar(
    filtros: Filtros = Depends(filtros_query),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=_settings.max_page_size),
    ordenar: str = Query(default="score", pattern="^(score|desconto|preco_asc|preco_desc|rentabilidade)$"),
):
    rows, total = bq.listar_imoveis(filtros, page=page, page_size=page_size, ordenar=ordenar)
    pages = max(1, -(-total // page_size))
    return {"items": rows, "total": total, "page": page, "pages": pages, "page_size": page_size}


@router.get("/facets", response_model=Facets)
def facets(modulo: str = Query(default="venda", pattern="^(venda|aluguel)$")):
    return bq.obter_facets(modulo)


@router.get("/mapa", response_model=list[PontoMapa])
def mapa(filtros: Filtros = Depends(filtros_query)):
    return bq.pontos_mapa(filtros)


# Declarado por último: senão "/facets" e "/mapa" casariam com {id_imovel}.
@router.get("/{id_imovel}", response_model=ImovelDetalhe)
def detalhe(id_imovel: str):
    imovel = bq.obter_imovel(id_imovel)
    if imovel is None:
        raise HTTPException(status_code=404, detail="Imóvel não encontrado.")
    return imovel
