"""Classe base dos portais.

A extração de detalhe é genérica (JSON-LD + regex sobre o texto da página),
portada do coletor OLX original. Cada portal define URLs, filtro de links e
domínios de imagem — e pode sobrescrever qualquer etapa se precisar.
"""
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from ..comum import parsing as p


class PortalBase:
    nome: str = ""            # ex.: "olx"
    fonte: str = ""           # valor gravado na coluna `fonte`
    dominios_imagem: list[str] = []
    experimental: bool = False  # True = seletores ainda não validados
    # True = o portal implementa extrair_anuncios_listagem(html, cidade, tipo)
    # e a coleta não precisa abrir cada anúncio.
    coleta_por_listagem: bool = False
    # Texto que indica que o HTML da listagem já trouxe os anúncios
    # (sem aspas: no payload RSC as aspas vêm escapadas).
    marcador_listagem: str = "listId"
    # Limite de páginas que o portal mostra por busca (None = config).
    max_paginas: int | None = None
    # True = url_listagem aceita `faixa=(min, max)` e a listagem informa
    # info["total"]; buscas acima do limite são divididas por preço.
    suporta_faixa_preco: bool = False
    por_pagina: int = 50
    # True = página vazia fora do fim conhecido é bloqueio (espera e, se
    # persistir, descarta a cidade e para o portal na execução).
    detecta_bloqueio: bool = False
    espera_detalhe_ms: int = 6000

    # ─── Interface obrigatória ────────────────────────────────────────────────
    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        raise NotImplementedError

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        raise NotImplementedError

    # ─── Nomes de arquivo (compatibilidade com uploads legados) ───────────────
    def prefixo_arquivo(self, tipo: str) -> str:
        return f"imoveis_{self.nome}_{tipo}"

    # ─── Identificação ────────────────────────────────────────────────────────
    def id_anuncio(self, url: str) -> str:
        raw = p.extract_id_from_url(url)
        # Prefixa a fonte para evitar colisão de IDs entre portais no BigQuery.
        return f"{self.nome}-{raw}" if self.nome != "olx" else raw

    # ─── Helpers Playwright ───────────────────────────────────────────────────
    @staticmethod
    def aceitar_cookies(page) -> None:
        botoes = [
            "button:has-text('Aceitar')", "button:has-text('Aceito')",
            "button:has-text('Continuar')", "button:has-text('Ok')",
            "button:has-text('OK')", "button:has-text('Entendi')",
            "button:has-text('Fechar')", "button:has-text('Concordo')",
        ]
        for selector in botoes:
            try:
                locator = page.locator(selector).first
                if locator.is_visible(timeout=1500):
                    locator.click(timeout=2500)
                    page.wait_for_timeout(1500)
                    return
            except Exception:
                continue

    @staticmethod
    def _try_get_text(page, selectors: list[str]) -> str:
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                if locator.count() > 0:
                    text = locator.inner_text(timeout=3000).strip()
                    if text:
                        return text
            except Exception:
                continue
        return ""

    @staticmethod
    def _extract_json_ld(page) -> dict:
        data: dict = {}
        try:
            for script in page.locator("script[type='application/ld+json']").all():
                try:
                    parsed = json.loads(script.inner_text())
                    items = parsed if isinstance(parsed, list) else [parsed]
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        if item.get("name"):
                            data["titulo_json"] = item["name"]
                        if item.get("description"):
                            data["descricao_json"] = item["description"]
                        if item.get("image"):
                            image = item["image"]
                            data["imagens_json"] = image if isinstance(image, list) else [image]
                        offers = item.get("offers")
                        if isinstance(offers, dict) and offers.get("price"):
                            data["preco_json"] = offers["price"]
                        geo = item.get("geo")
                        if isinstance(geo, dict):
                            data["latitude"] = geo.get("latitude")
                            data["longitude"] = geo.get("longitude")
                except Exception:
                    continue
        except Exception:
            pass
        return data

    def _extract_images(self, page) -> list[str]:
        images: list[str] = []
        try:
            raw_images = page.locator("img").evaluate_all(
                """imgs => imgs.map(img => ({
                    src: img.src || '',
                    currentSrc: img.currentSrc || '',
                    dataSrc: img.getAttribute('data-src') || '',
                    srcset: img.getAttribute('srcset') || ''
                }))"""
            )
            blocked = ["logo", "icon", "avatar", "profile", "placeholder", "sprite"]
            for img in raw_images:
                sources = [img.get("src"), img.get("currentSrc"), img.get("dataSrc")]
                srcset = img.get("srcset") or ""
                if srcset:
                    sources.append(srcset.split(",")[0].strip().split(" ")[0])
                for src in sources:
                    if not isinstance(src, str) or not src.strip():
                        continue
                    src = src.strip()
                    low = src.lower()
                    if not any(dom in low for dom in self.dominios_imagem):
                        continue
                    if any(b in low for b in blocked):
                        continue
                    if src not in images:
                        images.append(src)
        except Exception:
            pass
        return images

    # ─── Coleta de links da listagem ──────────────────────────────────────────
    def coletar_links(self, page, cidade: dict, tipo: str) -> list[str]:
        try:
            page.wait_for_timeout(8000)
            page.wait_for_selector("a", timeout=20000)
        except PlaywrightTimeoutError:
            return []

        for _ in range(12):
            page.mouse.wheel(0, 4500)
            page.wait_for_timeout(1800)

        try:
            anchors = page.locator("a").evaluate_all("els => els.map(el => el.href || '')")
        except Exception:
            return []

        links, seen = [], set()
        for raw in anchors:
            link = (raw or "").strip()
            if not link or not self.eh_link_anuncio(link, cidade, tipo):
                continue
            link = link.split("#")[0].split("?")[0].rstrip("/")
            if link not in seen:
                seen.add(link)
                links.append(link)
        return links

    # ─── Extração de detalhe (genérica) ───────────────────────────────────────
    def extrair_detalhe(self, page, url: str, cidade: dict, tipo: str) -> Optional[dict]:
        try:
            page.goto(url, wait_until="commit", timeout=90000)
        except PlaywrightTimeoutError:
            return None

        page.wait_for_timeout(self.espera_detalhe_ms)
        self.aceitar_cookies(page)

        try:
            full_text = page.locator("body").inner_text()
        except Exception:
            return None

        lines = [l.strip() for l in full_text.splitlines() if l.strip()]
        if not lines:
            return None

        json_data = self._extract_json_ld(page)
        imagens = self._extract_images(page)
        for img in json_data.get("imagens_json", []):
            url_img = p.safe_image_url(img)
            if url_img and url_img not in imagens:
                imagens.insert(0, url_img)
        imagens = [i for i in (p.safe_image_url(i) for i in imagens) if i]

        titulo = self._try_get_text(page, ["h1", "[data-testid='ad-title']", "title"])
        if not titulo:
            titulo = json_data.get("titulo_json") or ""
        if not titulo:
            for line in lines[:30]:
                if len(line) > 10 and self.nome not in line.lower():
                    titulo = line[:250]
                    break
        if not titulo:
            titulo = lines[0][:250]

        price_text = self._try_get_text(
            page, ["[data-testid='ad-price']", "h2", "span:has-text('R$')"]
        )
        preco = p.parse_price(price_text) if price_text else p.parse_price(full_text)
        if preco is None and json_data.get("preco_json"):
            try:
                preco = float(json_data["preco_json"])
            except Exception:
                preco = None

        descricao = self._try_get_text(page, ["[data-testid='ad-description']"])
        if not descricao:
            descricao = json_data.get("descricao_json") or ""
        if not descricao:
            match = re.search(
                r"Descrição\s*(.*?)(?:Detalhes|Localização|Publicado|Denunciar|R\$)",
                full_text, flags=re.IGNORECASE | re.DOTALL,
            )
            descricao = match.group(1) if match else ""

        bairro, cidade_nome, estado = p.extract_location_from_text(
            full_text, cidade["nome"], cidade["uf"]
        )

        endereco = ""
        cidade_norm = p.normalize_for_match(cidade["nome"])
        uf_norm = p.normalize_for_match(cidade["uf"])
        for line in lines:
            line_norm = p.normalize_for_match(line)
            if cidade_norm in line_norm and uf_norm in line_norm:
                endereco = line
                break

        categoria = tipo.removesuffix("_aluguel")
        tipo_imovel = {"terrenos": "terreno", "apartamentos": "apartamento"}.get(categoria, "casa")

        return {
            "id_imovel": self.id_anuncio(url),
            "titulo": p.clean_text(titulo)[:250],
            "descricao": p.clean_text(descricao)[:4000],
            "tipo_imovel": tipo_imovel,
            "finalidade": "aluguel" if tipo.endswith("_aluguel") else "venda",
            "preco_anunciado": preco,
            "condominio": p.parse_money_by_label("condom[ií]nio", full_text),
            "iptu": p.parse_money_by_label("iptu", full_text),
            "area_total_m2": p.parse_area(full_text),
            "area_construida_m2": None,
            "quartos": p.parse_int_feature(r"(\d+)\s+quarto", full_text),
            "banheiros": p.parse_int_feature(r"(\d+)\s+banheiro", full_text),
            "vagas_garagem": p.parse_int_feature(r"(\d+)\s+vaga", full_text),
            "bairro": bairro,
            "cidade": cidade_nome,
            "estado": estado,
            "endereco_texto": endereco,
            "latitude": json_data.get("latitude"),
            "longitude": json_data.get("longitude"),
            "anunciante": "",
            "fonte": self.fonte,
            "url_anuncio": url,
            "imagem_principal_url": imagens[0] if imagens else "",
            "imagens_urls": "|".join(imagens),
            "qtd_imagens": len(imagens),
            "data_coleta": datetime.now().date().isoformat(),
            "ativo": True,
        }

    @staticmethod
    def salvar_debug(page, prefix: str) -> None:
        Path("debug").mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            (Path("debug") / f"{prefix}_{ts}.html").write_text(page.content(), encoding="utf-8")
            page.screenshot(path=f"debug/{prefix}_{ts}.png", full_page=True)
        except Exception:
            pass
