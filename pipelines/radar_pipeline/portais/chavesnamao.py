"""Portal Chaves na Mão — EXPERIMENTAL.

⚠️ Valide os seletores rodando:
    python -m radar_pipeline coletar --portal chavesnamao --tipo casas --cidades boituva
"""
import re

from .base import PortalBase

CAMINHOS_TIPO = {
    "casas": "casas-a-venda",
    "terrenos": "terrenos-a-venda",
}


class PortalChavesNaMao(PortalBase):
    nome = "chavesnamao"
    fonte = "chavesnamao_playwright"
    dominios_imagem = ["chavesnamao", "cnm-cdn", "cloudfront", "akamai"]
    experimental = True

    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        base = (
            f"https://www.chavesnamao.com.br/{CAMINHOS_TIPO[tipo]}/"
            f"{cidade['uf'].lower()}-{cidade['slug']}/"
        )
        if pagina <= 1:
            return base
        return f"{base}?pg={pagina}"

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        if "chavesnamao.com.br" not in low:
            return False
        if re.search(r"[?&]pg=\d+", low):
            return False
        # Anúncios costumam terminar com /id-<digitos>/
        return bool(re.search(r"id-?\d{5,}", low))
