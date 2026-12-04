"""Acesso ao BigQuery com queries parametrizadas e filtros no SQL.

NOTA: as regras de negócio (filtro de aluguel, preço mínimo, correção de
grafia de cidade) idealmente devem migrar para a própria view/pipeline no
BigQuery. Estão centralizadas aqui como fonte única no app.
"""
import hashlib
import json
import logging
import re
import threading
from functools import lru_cache
from typing import Any

from cachetools import TTLCache
from google.cloud import bigquery

from ..config import get_settings
from ..schemas import Filtros

ALUGUEL_REGEX = (
    r"(aluguel|alugar|locacao|locação|mensal|por mes|por mês|/aluguel|"
    r"para-alugar|para alugar)"
)

# Correção de grafia até ser resolvida no pipeline
CIDADE_NORMALIZADA = (
    "CASE WHEN LOWER(TRIM(cidade)) = 'largato' THEN 'Lagarto' "
    "ELSE TRIM(cidade) END"
)

ORDENACOES = {
    "score": "score_final_radar DESC",
    "desconto": "percentual_abaixo_mediana DESC",
    "preco_asc": "preco_anunciado ASC",
    "preco_desc": "preco_anunciado DESC",
    "rentabilidade": "rentabilidade_bruta_pct DESC NULLS LAST",
}

# Preço mínimo plausível por módulo (aluguel é valor mensal)
PRECO_MINIMO = {"venda": None, "aluguel": 300}

_settings = get_settings()
_cache: TTLCache = TTLCache(maxsize=256, ttl=_settings.cache_ttl_seconds)

# Quando ativo (via thread de warmup), _cached recomputa mesmo com cache válido,
# renovando as entradas antes de o TTL expirar.
_refresh_local = threading.local()


@lru_cache(maxsize=1)
def get_client() -> bigquery.Client:
    return bigquery.Client(project=_settings.project_id)


def _base_where() -> str:
    # O filtro de texto "aluguel" só faz sentido no módulo de venda: lá ele
    # pega anúncios de locação cadastrados na categoria errada.
    return f"""
        preco_anunciado IS NOT NULL
        AND preco_m2 IS NOT NULL
        AND preco_anunciado >= @preco_minimo
        AND LOWER(TRIM(CAST(finalidade AS STRING))) = @finalidade
        AND (@finalidade = 'aluguel' OR NOT REGEXP_CONTAINS(
            LOWER(CONCAT(
                IFNULL(CAST(titulo AS STRING), ''), ' ',
                IFNULL(CAST(descricao AS STRING), ''), ' ',
                IFNULL(CAST(url_anuncio AS STRING), '')
            )), @aluguel_regex))
        AND REGEXP_CONTAINS(TRIM(CAST(imagem_principal_url AS STRING)), r'^https?://')
    """


def _build_filtros(filtros: Filtros) -> tuple[str, list[Any]]:
    """Retorna (cláusulas SQL adicionais, parâmetros de query)."""
    clausulas: list[str] = []
    params: list[Any] = [
        bigquery.ScalarQueryParameter(
            "preco_minimo", "INT64", PRECO_MINIMO[filtros.modulo] or _settings.preco_minimo_venda
        ),
        bigquery.ScalarQueryParameter("finalidade", "STRING", filtros.modulo),
        bigquery.ScalarQueryParameter("aluguel_regex", "STRING", ALUGUEL_REGEX),
    ]

    if filtros.cidades:
        clausulas.append(f"AND {CIDADE_NORMALIZADA} IN UNNEST(@cidades)")
        params.append(bigquery.ArrayQueryParameter("cidades", "STRING", filtros.cidades))
    if filtros.bairros:
        clausulas.append("AND TRIM(bairro) IN UNNEST(@bairros)")
        params.append(bigquery.ArrayQueryParameter("bairros", "STRING", filtros.bairros))
    if filtros.tipos:
        clausulas.append("AND TRIM(tipo_imovel) IN UNNEST(@tipos)")
        params.append(bigquery.ArrayQueryParameter("tipos", "STRING", filtros.tipos))
    if filtros.classificacoes:
        clausulas.append("AND TRIM(classificacao_final_radar) IN UNNEST(@classificacoes)")
        params.append(
            bigquery.ArrayQueryParameter("classificacoes", "STRING", filtros.classificacoes)
        )
    if filtros.score_min > 0:
        clausulas.append("AND IFNULL(score_final_radar, 0) >= @score_min")
        params.append(bigquery.ScalarQueryParameter("score_min", "FLOAT64", filtros.score_min))
    if filtros.desconto_min > 0:
        clausulas.append("AND IFNULL(percentual_abaixo_mediana, 0) >= @desconto_min")
        params.append(
            bigquery.ScalarQueryParameter("desconto_min", "FLOAT64", filtros.desconto_min)
        )
    if filtros.busca and filtros.busca.strip():
        clausulas.append(
            "AND REGEXP_CONTAINS(LOWER(CONCAT("
            "IFNULL(titulo,''),' ',IFNULL(bairro,''),' ',"
            "IFNULL(cidade,''),' ',IFNULL(tipo_imovel,''))), @busca)"
        )
        # escapa caracteres de regex do termo buscado
        params.append(
            bigquery.ScalarQueryParameter(
                "busca", "STRING", re.escape(filtros.busca.strip().lower())
            )
        )

    return "\n".join(clausulas), params


def limpar_cache() -> None:
    _cache.clear()


def _run(sql: str, params: list[Any]) -> list[dict]:
    if _settings.modo_local:
        from . import local_db

        return local_db.run(sql, params)
    job_config = bigquery.QueryJobConfig(query_parameters=params)
    rows = get_client().query(sql, job_config=job_config).result()
    return [dict(row) for row in rows]


def _cached(key_parts: dict, sql: str, params: list[Any]) -> list[dict]:
    if _settings.modo_local:
        # recarrega (e limpa o cache) se os CSVs ou a view mudaram — tem de vir
        # antes da consulta ao cache, senão um resultado antigo nunca expira
        from . import local_db

        local_db.garantir_atualizado()
    key = hashlib.sha256(json.dumps(key_parts, sort_keys=True, default=str).encode()).hexdigest()
    forcar = getattr(_refresh_local, "forcar", False)
    if forcar or key not in _cache:
        _cache[key] = _run(sql, params)
    return _cache[key]


_COLUNAS_IMOVEL = f"""
    CAST(id_imovel AS STRING) AS id_imovel,
    titulo,
    {CIDADE_NORMALIZADA} AS cidade,
    TRIM(bairro) AS bairro,
    TRIM(tipo_imovel) AS tipo_imovel,
    CAST(preco_anunciado AS FLOAT64) AS preco,
    CAST(preco_m2 AS FLOAT64) AS preco_m2,
    CAST(mediana_preco_m2_regiao AS FLOAT64) AS mediana_preco_m2_regiao,
    CAST(area_total_m2 AS FLOAT64) AS area_total_m2,
    CAST(quartos AS INT64) AS quartos,
    CAST(banheiros AS INT64) AS banheiros,
    CAST(vagas_garagem AS INT64) AS vagas_garagem,
    CAST(percentual_abaixo_mediana AS FLOAT64) AS percentual_abaixo_mediana,
    CAST(score_final_radar AS FLOAT64) AS score,
    classificacao_final_radar AS classificacao,
    motivo_final_radar AS motivo,
    imagem_principal_url AS imagem_url,
    url_anuncio,
    CAST(latitude AS FLOAT64) AS latitude,
    CAST(longitude AS FLOAT64) AS longitude,
    CAST(possivel_duplicado AS BOOL) AS possivel_duplicado,
    CAST(menor_preco_entre_similares AS BOOL) AS menor_preco_entre_similares,
    CAST(qtd_anuncios_similares AS INT64) AS qtd_anuncios_similares,
    CAST(diferenca_para_menor_preco AS FLOAT64) AS diferenca_para_menor_preco,
    liquidez_bairro,
    perfil_bairro,
    nivel_valorizacao,
    CAST(dias_anunciado AS INT64) AS dias_anunciado,
    CAST(percentual_queda_preco AS FLOAT64) AS percentual_queda_preco,
    sinal_negociacao,
    CAST(preco_anterior AS FLOAT64) AS preco_anterior,
    CAST(data_publicacao AS STRING) AS data_publicacao,
    finalidade,
    CAST(aluguel_estimado AS FLOAT64) AS aluguel_estimado,
    CAST(rentabilidade_bruta_pct AS FLOAT64) AS rentabilidade_bruta_pct,
    criterio_aluguel
"""

_COLUNAS_DETALHE = """
    descricao,
    endereco_texto,
    anunciante,
    imagens_urls,
    criterio_comparacao,
    CAST(qtd_imoveis_regiao AS INT64) AS qtd_imoveis_regiao,
    CAST(condominio AS FLOAT64) AS condominio,
    CAST(iptu AS FLOAT64) AS iptu,
    CAST(score_preco AS FLOAT64) AS score_preco,
    CAST(score_queda AS FLOAT64) AS score_queda,
    CAST(score_tempo AS FLOAT64) AS score_tempo,
    CAST(score_liquidez AS FLOAT64) AS score_liquidez,
    CAST(score_dados AS FLOAT64) AS score_dados,
    CAST(score_duplicidade AS FLOAT64) AS score_duplicidade,
    CAST(indice_aquecimento_bairro AS FLOAT64) AS indice_aquecimento_bairro,
    CAST(idade_estoque_bairro AS FLOAT64) AS idade_estoque_bairro,
    CAST(tempo_ate_sair_bairro AS FLOAT64) AS tempo_ate_sair_bairro,
    metodo_liquidez
"""


def listar_imoveis(
    filtros: Filtros, page: int, page_size: int, ordenar: str
) -> tuple[list[dict], int]:
    extra, params = _build_filtros(filtros)
    order_by = ORDENACOES.get(ordenar, ORDENACOES["score"])
    offset = (page - 1) * page_size
    params += [
        bigquery.ScalarQueryParameter("limit", "INT64", page_size),
        bigquery.ScalarQueryParameter("offset", "INT64", offset),
    ]
    sql = f"""
        SELECT {_COLUNAS_IMOVEL}, COUNT(*) OVER() AS _total
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
        ORDER BY {order_by}
        LIMIT @limit OFFSET @offset
    """
    cached = _cached(
        {"fn": "listar", "f": filtros.model_dump(), "p": page, "ps": page_size, "o": ordenar},
        sql,
        params,
    )
    total = int(cached[0]["_total"]) if cached else 0
    # copia para não mutar as linhas guardadas no cache
    rows = [{k: v for k, v in r.items() if k != "_total"} for r in cached]
    return rows, total


def obter_imovel(id_imovel: str) -> dict | None:
    """Detalhe completo + até 6 comparáveis (mesma cidade, tipo e bairro)."""
    params = [bigquery.ScalarQueryParameter("id", "STRING", id_imovel)]
    sql = f"""
        SELECT {_COLUNAS_IMOVEL}, {_COLUNAS_DETALHE}
        FROM {_settings.tabela_oportunidades}
        WHERE CAST(id_imovel AS STRING) = @id
        LIMIT 1
    """
    rows = _cached({"fn": "imovel", "id": id_imovel}, sql, params)
    if not rows:
        return None
    r = dict(rows[0])

    imagens = [u for u in str(r.pop("imagens_urls") or "").split("|") if u.startswith("http")]
    r["imagens"] = imagens or ([r["imagem_url"]] if r.get("imagem_url") else [])
    r["composicao_score"] = {
        k: r.pop(f"score_{k}") for k in ("preco", "queda", "tempo", "liquidez", "dados", "duplicidade")
    }

    extra, params_cmp = _build_filtros(Filtros(modulo=r.get("finalidade") or "venda"))
    params_cmp += [
        bigquery.ScalarQueryParameter("id", "STRING", id_imovel),
        bigquery.ScalarQueryParameter("cidade", "STRING", r.get("cidade") or ""),
        bigquery.ScalarQueryParameter("bairro", "STRING", r.get("bairro") or ""),
        bigquery.ScalarQueryParameter("tipo", "STRING", r.get("tipo_imovel") or ""),
    ]
    sql_cmp = f"""
        SELECT {_COLUNAS_IMOVEL}
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
          AND CAST(id_imovel AS STRING) != @id
          AND {CIDADE_NORMALIZADA} = @cidade
          AND TRIM(bairro) = @bairro
          AND TRIM(tipo_imovel) = @tipo
        ORDER BY score_final_radar DESC
        LIMIT 6
    """
    r["comparaveis"] = _cached({"fn": "comparaveis", "id": id_imovel}, sql_cmp, params_cmp)
    return r


def liquidez_bairros(filtros: Filtros) -> list[dict]:
    """Termômetro por bairro (e linha da cidade) para o módulo/cidades/tipos filtrados."""
    clausulas = ["finalidade = @finalidade"]
    params: list[Any] = [bigquery.ScalarQueryParameter("finalidade", "STRING", filtros.modulo)]
    if filtros.cidades:
        clausulas.append(f"{CIDADE_NORMALIZADA} IN UNNEST(@cidades)")
        params.append(bigquery.ArrayQueryParameter("cidades", "STRING", filtros.cidades))
    if filtros.tipos:
        clausulas.append("tipo_imovel IN UNNEST(@tipos)")
        params.append(bigquery.ArrayQueryParameter("tipos", "STRING", [t.lower() for t in filtros.tipos]))
    sql = f"""
        SELECT
            nivel,
            {CIDADE_NORMALIZADA} AS cidade,
            tipo_imovel,
            bairro,
            CAST(estoque_ativo AS INT64) AS estoque_ativo,
            CAST(idade_mediana_estoque AS FLOAT64) AS idade_mediana_estoque,
            CAST(idade_mediana_cidade AS FLOAT64) AS idade_mediana_cidade,
            CAST(saidas_90d AS INT64) AS saidas_90d,
            CAST(tempo_mediano_ate_sair AS FLOAT64) AS tempo_mediano_ate_sair,
            CAST(meses_de_estoque AS FLOAT64) AS meses_de_estoque,
            CAST(coletas_90d AS INT64) AS coletas_90d,
            metodo,
            CAST(indice_aquecimento AS FLOAT64) AS indice_aquecimento,
            termometro
        FROM {_settings.tabela_liquidez}
        WHERE {" AND ".join(clausulas)}
        ORDER BY nivel DESC, indice_aquecimento DESC, estoque_ativo DESC
    """
    return _cached({"fn": "liquidez", "f": filtros.model_dump()}, sql, params)


def pontos_mapa(filtros: Filtros, limite: int = 1500) -> list[dict]:
    extra, params = _build_filtros(filtros)
    params.append(bigquery.ScalarQueryParameter("limit", "INT64", limite))
    sql = f"""
        SELECT
            CAST(id_imovel AS STRING) AS id_imovel,
            titulo,
            {CIDADE_NORMALIZADA} AS cidade,
            TRIM(bairro) AS bairro,
            CAST(preco_anunciado AS FLOAT64) AS preco,
            CAST(score_final_radar AS FLOAT64) AS score,
            classificacao_final_radar AS classificacao,
            CAST(percentual_abaixo_mediana AS FLOAT64) AS percentual_abaixo_mediana,
            url_anuncio,
            CAST(latitude AS FLOAT64) AS latitude,
            CAST(longitude AS FLOAT64) AS longitude
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
          AND latitude IS NOT NULL AND longitude IS NOT NULL
        ORDER BY score_final_radar DESC
        LIMIT @limit
    """
    return _cached({"fn": "mapa", "f": filtros.model_dump(), "l": limite}, sql, params)


def obter_stats(filtros: Filtros) -> dict:
    extra, params = _build_filtros(filtros)
    sql_kpis = f"""
        SELECT
            COUNT(*) AS total_imoveis,
            COUNT(DISTINCT {CIDADE_NORMALIZADA}) AS cidades,
            COUNT(DISTINCT TRIM(bairro)) AS bairros,
            -- média só entre os que estão abaixo da mediana (os demais não são oportunidade)
            AVG(IF(percentual_abaixo_mediana > 0, percentual_abaixo_mediana, NULL)) AS desconto_medio,
            MAX(score_final_radar) AS maior_score,
            COUNTIF(IFNULL(CAST(possivel_duplicado AS BOOL), FALSE)) AS possiveis_duplicados,
            COUNTIF(LOWER(classificacao_final_radar) LIKE '%forte%') AS oportunidades_fortes,
            AVG(preco_m2) AS preco_m2_medio,
            APPROX_QUANTILES(preco_anunciado, 2)[OFFSET(1)] AS preco_mediano,
            AVG(rentabilidade_bruta_pct) AS rentabilidade_media
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
    """
    kpis_rows = _cached({"fn": "kpis", "f": filtros.model_dump()}, sql_kpis, list(params))

    sql_cidades = f"""
        SELECT
            {CIDADE_NORMALIZADA} AS cidade,
            COUNT(*) AS qtd,
            AVG(score_final_radar) AS score_medio
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
        GROUP BY cidade
        ORDER BY qtd DESC
    """
    cidades = _cached({"fn": "por_cidade", "f": filtros.model_dump()}, sql_cidades, list(params))

    kpis = kpis_rows[0] if kpis_rows else {}
    return {
        "kpis": {
            "total_imoveis": int(kpis.get("total_imoveis") or 0),
            "cidades": int(kpis.get("cidades") or 0),
            "bairros": int(kpis.get("bairros") or 0),
            "desconto_medio": kpis.get("desconto_medio"),
            "maior_score": kpis.get("maior_score"),
            "possiveis_duplicados": int(kpis.get("possiveis_duplicados") or 0),
            "oportunidades_fortes": int(kpis.get("oportunidades_fortes") or 0),
            "preco_m2_medio": kpis.get("preco_m2_medio"),
            "preco_mediano": kpis.get("preco_mediano"),
            "rentabilidade_media": kpis.get("rentabilidade_media"),
        },
        "por_cidade": cidades,
    }


def agregados_bairros(filtros: Filtros, limite: int = 100) -> list[dict]:
    extra, params = _build_filtros(filtros)
    params.append(bigquery.ScalarQueryParameter("limit", "INT64", limite))
    sql = f"""
        SELECT
            {CIDADE_NORMALIZADA} AS cidade,
            IFNULL(TRIM(bairro), 'Não informado') AS bairro,
            COUNT(*) AS qtd_imoveis,
            ROUND(AVG(score_final_radar), 1) AS score_medio,
            ROUND(AVG(percentual_abaixo_mediana), 1) AS desconto_medio,
            ROUND(AVG(preco_m2), 0) AS preco_m2_medio,
            ROUND(AVG(preco_anunciado), 0) AS preco_medio,
            COUNTIF(IFNULL(CAST(possivel_duplicado AS BOOL), FALSE)) AS possiveis_duplicados
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
        GROUP BY cidade, bairro
        ORDER BY score_medio DESC, qtd_imoveis DESC
        LIMIT @limit
    """
    return _cached({"fn": "bairros", "f": filtros.model_dump(), "l": limite}, sql, params)


def obter_facets(modulo: str = "venda") -> dict:
    filtros_vazios = Filtros(modulo=modulo)
    extra, params = _build_filtros(filtros_vazios)
    sql = f"""
        SELECT
            ARRAY_AGG(DISTINCT {CIDADE_NORMALIZADA} IGNORE NULLS ORDER BY {CIDADE_NORMALIZADA}) AS cidades,
            ARRAY_AGG(DISTINCT TRIM(bairro) IGNORE NULLS ORDER BY TRIM(bairro)) AS bairros,
            ARRAY_AGG(DISTINCT TRIM(tipo_imovel) IGNORE NULLS ORDER BY TRIM(tipo_imovel)) AS tipos,
            ARRAY_AGG(DISTINCT TRIM(classificacao_final_radar) IGNORE NULLS
                      ORDER BY TRIM(classificacao_final_radar)) AS classificacoes
        FROM {_settings.tabela_oportunidades}
        WHERE {_base_where()} {extra}
    """
    rows = _cached({"fn": "facets", "m": modulo}, sql, params)
    if not rows:
        return {"cidades": [], "bairros": [], "tipos": [], "classificacoes": []}
    r = rows[0]
    return {
        "cidades": list(r.get("cidades") or []),
        "bairros": list(r.get("bairros") or []),
        "tipos": list(r.get("tipos") or []),
        "classificacoes": list(r.get("classificacoes") or []),
    }


def contexto_ia(filtros: Filtros, limite: int = 80) -> str:
    """Top imóveis em CSV compacto para contexto do modelo."""
    rows, _ = listar_imoveis(filtros, page=1, page_size=min(limite, _settings.max_page_size), ordenar="score")
    if not rows:
        return "Sem dados nos filtros atuais."
    colunas = [
        "titulo", "cidade", "bairro", "tipo_imovel", "preco", "area_total_m2",
        "preco_m2", "mediana_preco_m2_regiao", "percentual_abaixo_mediana",
        "score", "classificacao", "motivo", "liquidez_bairro", "nivel_valorizacao",
        "dias_anunciado", "percentual_queda_preco", "sinal_negociacao", "url_anuncio",
    ]
    linhas = [";".join(colunas)]
    for r in rows:
        linhas.append(";".join(str(r.get(c, "") or "").replace(";", ",") for c in colunas))
    return "\n".join(linhas)


def aquecer_cache() -> None:
    """Executa as consultas mais comuns (sem filtros) e renova o cache.

    Roda com refresh forçado: mesmo que a entrada ainda esteja válida, ela é
    recomputada — assim nenhum usuário paga o custo da consulta fria.
    """
    logger = logging.getLogger(__name__)
    etapas = []
    for modulo in ("venda", "aluguel"):
        f = Filtros(modulo=modulo)
        etapas += [
            (f"{modulo}/facets", lambda m=modulo: obter_facets(m)),
            (f"{modulo}/stats", lambda f=f: obter_stats(f)),
            (f"{modulo}/bairros", lambda f=f: agregados_bairros(f)),
            (f"{modulo}/imoveis", lambda f=f: listar_imoveis(f, page=1, page_size=12, ordenar="score")),
            (f"{modulo}/mapa", lambda f=f: pontos_mapa(f)),
        ]
    _refresh_local.forcar = True
    try:
        for nome, fn in etapas:
            try:
                fn()
                logger.info("Warmup ok: %s", nome)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Warmup falhou em %s: %s", nome, exc)
    finally:
        _refresh_local.forcar = False


def contexto_bairros_ia(filtros: Filtros, limite: int = 40) -> str:
    rows = agregados_bairros(filtros, limite=limite)
    if not rows:
        return "Sem dados agregados por bairro."
    colunas = [
        "cidade", "bairro", "qtd_imoveis", "score_medio", "desconto_medio",
        "preco_m2_medio", "preco_medio", "possiveis_duplicados",
    ]
    linhas = [";".join(colunas)]
    for r in rows:
        linhas.append(";".join(str(r.get(c, "") or "") for c in colunas))
    return "\n".join(linhas)
