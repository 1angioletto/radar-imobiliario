"""Portal OLX.

Modo principal: lê os anúncios estruturados embutidos na página de listagem
(`extrair_anuncios_listagem`). O modo antigo — abrir cada anúncio e raspar o
texto — continua disponível via `coletar_links`/`extrair_detalhe` da base e é
usado só para enriquecer anúncios novos com a descrição.
"""
import html as html_lib
import json
import re
from collections import Counter
from datetime import datetime
from typing import Optional

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from .. import config
from ..comum import parsing as p
from ..comum.dados_embutidos import objetos_com_campo
from .base import PortalBase

# (categoria, finalidade) → trecho do path da OLX
CAMINHOS_TIPO = {
    ("casas", "venda"): "imoveis/venda/casas",
    ("casas", "aluguel"): "imoveis/aluguel/casas",
    ("apartamentos", "venda"): "imoveis/venda/apartamentos",
    ("apartamentos", "aluguel"): "imoveis/aluguel/apartamentos",
    ("terrenos", "venda"): "imoveis/terrenos/lotes/compra",
}
TIPO_IMOVEL = {"casas": "casa", "apartamentos": "apartamento", "terrenos": "terreno"}

PADROES_BLOQUEADOS = [
    "/account", "/chat", "/favoritos", "/ajuda", "/anunciar",
    "/autos-e-pecas", "/eletronicos-e-celulares", "/servicos",
    "/moda-e-beleza", "/para-a-sua-casa", "/moveis",
]

PALAVRAS_TIPO = {
    "casas": ["casa"],
    "apartamentos": ["apartamento", "apto"],
    "terrenos": ["terreno", "lote"],
}

# Trechos aceitos em `categoryName` (normalizado) por tipo coletado.
CATEGORIAS_TIPO = {
    "casas": ["casa"],
    "apartamentos": ["apartamento"],
    "terrenos": ["terreno", "lote"],
}


_RE_INITIAL_DATA = re.compile(r'<script[^>]*id="initial-data"[^>]*data-json="([^"]*)"', re.S)


def _html_para_texto(valor: str) -> str:
    texto = re.sub(r"<br\s*/?>", "\n", valor or "", flags=re.I)
    texto = html_lib.unescape(re.sub(r"<[^>]+>", " ", texto))
    linhas = [re.sub(r"[ \t]+", " ", l).strip() for l in texto.splitlines()]
    return "\n".join(l for l in linhas if l)


def extrair_detalhe_initial_data(html: str) -> Optional[dict]:
    """Campos de enriquecimento a partir do JSON `initial-data` do anúncio."""
    m = _RE_INITIAL_DATA.search(html)
    if not m:
        return None
    try:
        ad = json.loads(html_lib.unescape(m.group(1))).get("ad") or {}
    except (json.JSONDecodeError, AttributeError):
        return None
    if not ad:
        return None

    loc = ad.get("location") or {}
    partes_end = [loc.get("address"), loc.get("neighbourhood")]
    cidade_uf = " - ".join(x for x in (loc.get("municipality"), loc.get("uf")) if x)
    cep = re.sub(r"\D", "", str(loc.get("zipcode") or ""))
    endereco = ", ".join(x for x in partes_end + [cidade_uf] if x)
    if len(cep) == 8:
        endereco += f", CEP {cep[:5]}-{cep[5:]}"

    def coord(v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return None
        return v if v != 0 else None

    return {
        "descricao": _html_para_texto(ad.get("description") or ad.get("body") or "")[:4000],
        "latitude": coord(loc.get("mapLati")),
        "longitude": coord(loc.get("mapLong")),
        "endereco_texto": endereco,
        "cep": cep if len(cep) == 8 else None,
    }


def _epoch_para_data(valor) -> Optional[str]:
    try:
        return datetime.fromtimestamp(int(valor)).date().isoformat()
    except (TypeError, ValueError, OSError):
        return None


class PortalOlx(PortalBase):
    nome = "olx"
    fonte = "olx_playwright"  # mantém o valor legado usado no BigQuery
    dominios_imagem = ["olx", "cloudfront", "img.olx", "apollo", "akamai"]
    experimental = False

    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        caminho = CAMINHOS_TIPO[config.decompor_tipo(tipo)]
        base = f"https://www.olx.com.br/{caminho}/{cidade['olx_regiao']}/{cidade['slug']}"
        if pagina <= 1:
            return base
        return f"{base}?o={pagina}"

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        if "olx.com.br" not in low:
            return False
        if any(pat in low for pat in PADROES_BLOQUEADOS):
            return False
        if re.search(r"[?&]o=\d+", low):
            return False
        base = self.url_listagem(cidade, tipo, 1).lower().rstrip("/")
        if low.rstrip("/") == base:
            return False

        palavras = PALAVRAS_TIPO[config.decompor_tipo(tipo)[0]]
        if re.search(r"-\d{6,}", low) and any(palavra in low for palavra in palavras):
            return True
        if any(f"/{palavra}" in low or f"{palavra}-" in low for palavra in palavras) and re.search(
            r"\d{6,}", low
        ):
            return True
        return False

    # ─── Coleta rápida: dados estruturados embutidos na listagem ─────────────
    # A OLX renderiza ~50 anúncios por página com preço, preço anterior,
    # bairro, área, quartos, fotos e data. Não é preciso abrir cada anúncio.
    coleta_por_listagem = True
    espera_detalhe_ms = 2500

    def extrair_anuncios_listagem(
        self, html: str, cidade: dict, tipo: str
    ) -> tuple[list[dict], Counter]:
        """Retorna (linhas no formato FIELDS, contadores do que foi descartado)."""
        info: Counter = Counter()
        anuncios = objetos_com_campo(html, "ads", "listId")
        info["brutos"] = len(anuncios)

        cidade_alvo = p.normalize_for_match(cidade["nome"])
        categoria_alvo, finalidade_alvo = config.decompor_tipo(tipo)
        palavras = CATEGORIAS_TIPO[categoria_alvo]
        hoje = datetime.now().date().isoformat()
        linhas = []

        for ad in anuncios:
            loc = ad.get("locationDetails") or {}
            municipio = loc.get("municipality") or ""
            if p.normalize_for_match(municipio) != cidade_alvo:
                # A OLX completa a página com cidades vizinhas da região;
                # elas são coletadas na execução da própria cidade.
                info["outra_cidade"] += 1
                continue

            categoria = p.normalize_for_match(ad.get("categoryName") or ad.get("category") or "")
            if categoria and not any(pal in categoria for pal in palavras):
                info[f"categoria:{ad.get('categoryName')}"] += 1
                continue

            props = {
                pr.get("name"): pr for pr in ad.get("properties") or [] if isinstance(pr, dict)
            }

            def valor(nome: str) -> str:
                return str((props.get(nome) or {}).get("value") or "")

            tipo_negocio = p.normalize_for_match(valor("real_estate_type"))
            finalidade = "aluguel" if tipo_negocio.startswith("aluguel") else "venda"
            if tipo_negocio and finalidade != finalidade_alvo:
                info[f"finalidade:{finalidade}"] += 1
                continue

            area = p.parse_area(valor("size"))
            rotulo_area = p.normalize_for_match((props.get("size") or {}).get("label"))
            imagens = [
                img.get("original") or img.get("originalWebp")
                for img in ad.get("images") or []
                if isinstance(img, dict) and (img.get("original") or img.get("originalWebp"))
            ]
            vendedor = ((ad.get("olxPay") or {}).get("transactionalSellerName") or "").strip()
            if not vendedor:
                vendedor = "profissional" if ad.get("professionalAd") else "particular"

            url = (ad.get("url") or "").split("?")[0].split("#")[0]

            linha = {
                "id_imovel": str(ad["listId"]),
                "titulo": p.clean_text(ad.get("subject"))[:250],
                "descricao": "",  # só vem na página do anúncio (enriquecimento opcional)
                "tipo_imovel": TIPO_IMOVEL[categoria_alvo],
                "finalidade": finalidade,
                "preco_anunciado": p.parse_price(ad.get("priceValue") or ad.get("price") or ""),
                "condominio": p.parse_price(valor("condominio")),
                "iptu": p.parse_price(valor("iptu")),
                "area_total_m2": area,
                "area_construida_m2": area if "constru" in rotulo_area else None,
                "quartos": p.parse_int(valor("rooms")),
                "banheiros": p.parse_int(valor("bathrooms")),
                "vagas_garagem": p.parse_int(valor("garage_spaces")),
                "bairro": p.clean_text(loc.get("neighbourhood")),
                "cidade": cidade["nome"],
                "estado": loc.get("uf") or cidade["uf"],
                "endereco_texto": p.clean_text(ad.get("location")),
                "latitude": None,
                "longitude": None,
                "anunciante": vendedor[:120],
                "fonte": self.fonte,
                "url_anuncio": url,
                "imagem_principal_url": imagens[0] if imagens else "",
                "imagens_urls": "|".join(imagens),
                "qtd_imagens": int(ad.get("imageCount") or len(imagens)),
                "data_coleta": hoje,
                "ativo": True,
                "preco_anterior": p.parse_price(ad.get("oldPrice") or ""),
                "data_publicacao": _epoch_para_data(ad.get("date")),
            }
            linhas.append(linha)

        info["aproveitados"] = len(linhas)
        return linhas, info

    # ─── Página do anúncio: JSON em <script id="initial-data" data-json="..."> ─
    def extrair_detalhe(self, page, url: str, cidade: dict, tipo: str) -> Optional[dict]:
        """Lê descrição real, coordenadas e CEP do JSON da página do anúncio.

        O modo genérico da base raspava o texto visível e pegava banners da
        OLX ("Consórcio fácil...") no lugar da descrição. Sem o JSON (anúncio
        removido, página de erro, bloqueio) retorna None em vez de raspar lixo.
        """
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except PlaywrightTimeoutError:
            return None
        try:
            page.wait_for_selector("script#initial-data", state="attached", timeout=10000)
        except PlaywrightTimeoutError:
            return None
        return extrair_detalhe_initial_data(page.content())

    def prefixo_arquivo(self, tipo: str) -> str:
        # Prefixos legados mantidos: casas → imoveis_olx_casas_*,
        # terrenos → imoveis_olx_*. Alvos novos: imoveis_olx_<alvo>_*.
        if tipo == "casas":
            return "imoveis_olx_casas"
        if tipo == "terrenos":
            return "imoveis_olx"
        return f"imoveis_olx_{tipo}"
