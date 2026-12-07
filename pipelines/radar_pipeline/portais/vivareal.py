"""Portal VivaReal (grupo OLX/Zap).

Modo listagem, como a OLX: a página de resultados vem renderizada no servidor
com 30 anúncios estruturados no payload RSC (`"listings":[...]`) — preço,
condomínio, IPTU, área, quartos, banheiros, vagas, bairro, rua, coordenadas,
fotos e anunciante. A página do anúncio só é aberta para buscar a descrição e
a data de publicação (enriquecimento de anúncios novos).

Particularidades:
- Cada busca mostra no máximo 50 páginas (1.500 anúncios). Cidades maiores são
  divididas em faixas de preço (`precoMinimo`/`precoMaximo`) pelo runner.
- O total da busca vem no payload (`totalCount`): a paginação para no fim
  exato, sem pedir páginas vazias.
- Busca de cidade sem cobertura no portal devolve 404 (ex.: Lagarto/SE).
- Algumas buscas completam a página com cidades vizinhas (Itu → Itupeva):
  filtramos pelo `address.city`.
"""
import json
import re
from collections import Counter
from datetime import date
from typing import Optional

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from .. import config
from ..comum import parsing as p
from ..comum.dados_embutidos import arrays_por_chave, texto_flight
from .base import PortalBase

# categoria → trecho do path (o mesmo para venda e aluguel)
CAMINHOS_TIPO = {
    "casas": "casa_residencial",
    "apartamentos": "apartamento_residencial",
    "terrenos": "lote-terreno_residencial",
}
TIPO_IMOVEL = {"casas": "casa", "apartamentos": "apartamento", "terrenos": "terreno"}

# Faixas iniciais de preço para dividir buscas com mais de 1.500 anúncios.
# Faixa que ainda passar do limite é dividida ao meio automaticamente.
FAIXAS_INICIAIS = {
    "venda": [0, 150_000, 250_000, 350_000, 450_000, 600_000, 800_000, 1_100_000, 1_600_000, 2_500_000, None],
    "aluguel": [0, 1_000, 1_500, 2_000, 2_800, 4_000, 6_000, None],
}

_APARTAMENTOS = {"APARTMENT", "KITNET", "PENTHOUSE", "FLAT", "DUPLEX", "TRIPLEX", "LOFT", "STUDIO"}


def categoria_unidade(unit_type: str) -> Optional[str]:
    """Categoria do Radar para o `unitType` do VivaReal (None = ambíguo).

    CONDOMINIUM aparece tanto em casas quanto em lotes de condomínio: aceito
    na categoria da busca.
    """
    u = (unit_type or "").upper()
    if u in _APARTAMENTOS:
        return "apartamentos"
    if "LAND" in u or "ALLOTMENT" in u:
        return "terrenos"
    if u == "HOME" or "HOUSE" in u:
        return "casas"
    return None


def _dict(valor) -> dict:
    """Campos ausentes vêm como "$undefined" no payload RSC."""
    return valor if isinstance(valor, dict) else {}


def _txt(valor) -> str:
    return valor if isinstance(valor, str) and not valor.startswith("$") else ""


def _menor(valores) -> Optional[float]:
    if not isinstance(valores, list):
        return None
    nums = [v for v in (valores or []) if isinstance(v, (int, float)) and v > 0]
    return min(nums) if nums else None


def _inteiro(valores) -> Optional[int]:
    v = _menor(valores)
    return int(v) if v is not None else None


def _url_imagem(src: str) -> str:
    return (
        (src or "")
        .replace("{description}", "foto")
        .replace("{action}", "fit-in")
        .replace("{width}", "870")
        .replace("{height}", "653")
    )


def _coordenada(valor) -> Optional[float]:
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    return v if v != 0 else None


class PortalVivaReal(PortalBase):
    nome = "vivareal"
    fonte = "vivareal_playwright"
    dominios_imagem = ["vivareal", "resizedimgs", "grupozap", "cloudfront"]
    experimental = False

    coleta_por_listagem = True
    marcador_listagem = "listings"
    por_pagina = 30
    max_paginas = 50  # a página 51+ devolve 404
    suporta_faixa_preco = True
    detecta_bloqueio = True  # Cloudflare corta após ~70 páginas seguidas
    espera_detalhe_ms = 2500

    # ─── URLs ────────────────────────────────────────────────────────────────
    def url_listagem(self, cidade: dict, tipo: str, pagina: int, faixa: tuple | None = None) -> str:
        categoria, finalidade = config.decompor_tipo(tipo)
        base = (
            f"https://www.vivareal.com.br/{finalidade}/{cidade['uf'].lower()}/"
            f"{cidade['slug']}/{CAMINHOS_TIPO[categoria]}/"
        )
        params = []
        if faixa:
            minimo, maximo = faixa
            if minimo:
                params.append(f"precoMinimo={minimo}")
            if maximo is not None:
                params.append(f"precoMaximo={maximo - 1}")  # faixas sem sobreposição
        if pagina > 1:
            params.append(f"pagina={pagina}")
        return base + ("?" + "&".join(params) if params else "")

    def faixas_iniciais(self, tipo: str) -> list:
        return FAIXAS_INICIAIS[config.decompor_tipo(tipo)[1]]

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        return "vivareal.com.br" in low and bool(re.search(r"/imovel/.*id-\d+", low))

    def prefixo_arquivo(self, tipo: str) -> str:
        return f"imoveis_vivareal_{tipo}"

    # ─── Listagem ────────────────────────────────────────────────────────────
    def extrair_anuncios_listagem(self, html: str, cidade: dict, tipo: str) -> tuple[list[dict], Counter]:
        """(linhas no formato FIELDS, contadores). `info["total"]` = total da busca."""
        info: Counter = Counter()
        texto = texto_flight(html)
        totais = re.findall(r'"totalCount"\s*:\s*(\d+)', texto)
        if totais:
            info["total"] = max(int(t) for t in totais)

        anuncios, vistos = [], set()
        for lista in arrays_por_chave(texto, "listings"):
            for ad in lista:
                if isinstance(ad, dict) and ad.get("id") and ad.get("href") and ad["id"] not in vistos:
                    vistos.add(ad["id"])
                    anuncios.append(ad)
        info["brutos"] = len(anuncios)

        cidade_alvo = p.normalize_for_match(cidade["nome"])
        categoria_alvo, finalidade_alvo = config.decompor_tipo(tipo)
        hoje = date.today().isoformat()
        linhas = []

        for ad in anuncios:
            end = _dict(ad.get("address"))
            if p.normalize_for_match(_txt(end.get("city")) or "") != cidade_alvo:
                info["outra_cidade"] += 1
                continue

            cat = categoria_unidade(ad.get("unitType"))
            if cat and cat != categoria_alvo:
                info[f"categoria:{ad.get('unitType')}"] += 1
                continue

            precos = _dict(ad.get("prices"))
            bloco = precos.get("rental" if finalidade_alvo == "aluguel" else "sale")
            bloco = _dict(bloco)
            if not bloco:
                info["sem_preco_da_finalidade"] += 1
                continue
            if finalidade_alvo == "aluguel" and (bloco.get("period") or "MONTHLY") != "MONTHLY":
                info[f"periodo:{bloco.get('period')}"] += 1
                continue

            am = _dict(ad.get("amenities"))
            area = _menor(am.get("usableAreas"))
            coords = _dict(end.get("coordinates"))
            imagens = [
                _url_imagem(img.get("dangerousSrc"))
                for img in _dict(ad.get("medias")).get("images") or []
                if isinstance(img, dict) and img.get("dangerousSrc")
            ]
            rua = " ".join(x for x in (_txt(end.get("street")), _txt(end.get("streetNumber"))) if x)
            cidade_uf = " - ".join(x for x in (_txt(end.get("city")), _txt(end.get("stateAcronym"))) if x)
            descricao = ad.get("description")
            if not isinstance(descricao, str) or descricao.startswith("$"):
                descricao = ""  # referência RSC: o texto vem na página do anúncio

            linhas.append({
                "id_imovel": f"{self.nome}-{ad['id']}",
                "titulo": p.clean_text(_txt(ad.get("title")))[:250],
                "descricao": descricao[:4000],
                "tipo_imovel": TIPO_IMOVEL[categoria_alvo],
                "finalidade": finalidade_alvo,
                "preco_anunciado": _menor(bloco.get("values")) or _menor([bloco.get("value")]),
                "condominio": _menor([bloco.get("condominium")]),
                "iptu": _menor([bloco.get("iptu")]),
                "area_total_m2": area,
                "area_construida_m2": area if categoria_alvo != "terrenos" else None,
                "quartos": _inteiro(am.get("bedrooms")),
                "banheiros": _inteiro(am.get("bathrooms")),
                "vagas_garagem": _inteiro(am.get("parkingSpaces")),
                "bairro": p.clean_text(_txt(end.get("neighborhood"))),
                "cidade": cidade["nome"],
                "estado": _txt(end.get("stateAcronym")) or cidade["uf"],
                "endereco_texto": ", ".join(x for x in (rua, _txt(end.get("neighborhood")), cidade_uf) if x),
                "latitude": _coordenada(coords.get("latitude")),
                "longitude": _coordenada(coords.get("longitude")),
                "anunciante": p.clean_text(_txt(_dict(ad.get("advertiser")).get("name")))[:120],
                "fonte": self.fonte,
                "url_anuncio": _txt(ad.get("href")).split("?")[0],
                "imagem_principal_url": imagens[0] if imagens else "",
                "imagens_urls": "|".join(imagens),
                "qtd_imagens": len(imagens),
                "data_coleta": hoje,
                "ativo": True,
                "preco_anterior": None,
                "data_publicacao": None,
            })

        info["aproveitados"] = len(linhas)
        return linhas, info

    # ─── Página do anúncio: descrição (JSON-LD Product) e data de criação ────
    def extrair_detalhe(self, page, url: str, cidade: dict, tipo: str) -> Optional[dict]:
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except PlaywrightTimeoutError:
            return None
        if resp is not None and resp.status >= 400:
            return None
        return extrair_detalhe_html(page.content())


_RE_LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)


def extrair_detalhe_html(html: str) -> Optional[dict]:
    descricao = ""
    for bloco in _RE_LD.findall(html):
        try:
            dado = json.loads(bloco)
        except json.JSONDecodeError:
            continue
        if isinstance(dado, dict) and dado.get("@type") == "Product":
            descricao = str(dado.get("description") or "")
            break
    m = re.search(r'"createdAt"\s*:\s*"(\d{4}-\d{2}-\d{2})', texto_flight(html))
    if not descricao and not m:
        return None
    linhas = [re.sub(r"[ \t]+", " ", l).strip() for l in descricao.splitlines()]
    return {
        "descricao": "\n".join(l for l in linhas if l)[:4000],
        "data_publicacao": m.group(1) if m else None,
    }
