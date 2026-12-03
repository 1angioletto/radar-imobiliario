from fastapi import APIRouter, Depends

from ..deps import filtros_query
from ..schemas import BairroAgg, Filtros, Stats
from ..services import bigquery as bq

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats", response_model=Stats)
def stats(filtros: Filtros = Depends(filtros_query)):
    return bq.obter_stats(filtros)


@router.get("/bairros", response_model=list[BairroAgg])
def bairros(filtros: Filtros = Depends(filtros_query)):
    return bq.agregados_bairros(filtros)
