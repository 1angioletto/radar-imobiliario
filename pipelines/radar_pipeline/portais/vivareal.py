"""Portal VivaReal — EXPERIMENTAL (mesmo grupo do Zap; estrutura parecida).

⚠️ Valide os seletores rodando:
    python -m radar_pipeline coletar --portal vivareal --tipo casas --cidades boituva
"""
import re

from .base import PortalBase

CAMINHOS_TIPO = {
    "casas": "casa_residencial",
    "terrenos": "lote-terreno_residencial",
}


class PortalVivaReal(PortalBase):
    nome = "vivareal"
    fonte = "vivareal_playwright"
    dominios_imagem = ["vivareal", "resizedimgs", "grupozap", "cloudfront"]
    experimental = True

    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        base = (
            f"https://www.vivareal.com.br/venda/{cidade['uf'].lower()}/"
            f"{cidade['slug']}/{CAMINHOS_TIPO[tipo]}/"
        )
        if pagina <= 1:
            return base
        return f"{base}?pagina={pagina}"

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        if "vivareal.com.br" not in low:
            return False
        # Anúncios: /imovel/<slug>-id-<digitos>/
        return bool(re.search(r"/imovel/.*id-\d+", low))
