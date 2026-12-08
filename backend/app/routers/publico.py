"""Rotas sem login: amostra de oportunidades para páginas de campanha.

Mostra poucos imóveis e só campos de vitrine (sem link do anúncio, título,
endereço ou coordenadas): o suficiente para mostrar o valor do Radar sem
entregar o produto pago.
"""
import unicodedata

from fastapi import APIRouter, HTTPException, Query

from ..schemas import Filtros
from ..services import bigquery as bq

router = APIRouter(prefix="/api/publico", tags=["publico"])

TAMANHO_AMOSTRA = 3
CAMPOS_AMOSTRA = (
    "bairro", "tipo_imovel", "preco", "area_total_m2", "quartos", "banheiros", "vagas_garagem",
    "percentual_abaixo_mediana", "classificacao", "imagem_url",
)


def slug(texto: str) -> str:
    """'Porto Feliz' -> 'porto-feliz'; 'Tatuí' -> 'tatui'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return "-".join(sem_acento.lower().split())


def _cidade(slug_cidade: str, modulo: str) -> str:
    # a lista de cidades atendidas é a whitelist: nada fora dela chega ao SQL
    for cidade in bq.obter_facets(modulo)["cidades"]:
        if slug(cidade) == slug_cidade:
            return cidade
    raise HTTPException(status_code=404, detail="Cidade não atendida.")


def _preco_normal(preco: float | None, pct: float | None) -> float | None:
    """Preço que o imóvel teria no preço normal do bairro."""
    if not preco or not pct or pct <= 0 or pct >= 100:
        return None
    return round(preco / (1 - pct / 100), -1)


@router.get("/vitrine/{slug_cidade}")
def vitrine(slug_cidade: str, modulo: str = Query(default="aluguel", pattern="^(venda|aluguel)$")):
    cidade = _cidade(slug_cidade.lower(), modulo)
    filtros = Filtros(modulo=modulo, cidades=[cidade])
    rows, total = bq.listar_imoveis(filtros, page=1, page_size=TAMANHO_AMOSTRA, ordenar="score")
    kpis = bq.obter_stats(filtros)["kpis"]
    amostra = []
    for r in rows:
        item = {k: r.get(k) for k in CAMPOS_AMOSTRA}
        item["preco_normal"] = _preco_normal(r.get("preco"), r.get("percentual_abaixo_mediana"))
        amostra.append(item)
    return {
        "cidade": cidade,
        "modulo": modulo,
        "total": total,
        "bairros": kpis["bairros"],
        "oportunidades_fortes": kpis["oportunidades_fortes"],
        "desconto_medio": kpis["desconto_medio"],
        "preco_mediano": kpis["preco_mediano"],
        "amostra": amostra,
    }


@router.get("/cidades")
def cidades(modulo: str = Query(default="aluguel", pattern="^(venda|aluguel)$")):
    """Cidades atendidas, para o sitemap e os links das páginas de campanha."""
    return [{"cidade": c, "slug": slug(c)} for c in bq.obter_facets(modulo)["cidades"]]
