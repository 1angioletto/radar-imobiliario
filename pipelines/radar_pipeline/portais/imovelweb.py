"""Portal Imovelweb — EXPERIMENTAL.

⚠️ Valide os seletores rodando:
    python -m radar_pipeline coletar --portal imovelweb --tipo casas --cidades boituva
"""
import re

from .base import PortalBase

CAMINHOS_TIPO = {
    "casas": "casas",
    "terrenos": "terrenos",
}


class PortalImovelweb(PortalBase):
    nome = "imovelweb"
    fonte = "imovelweb_playwright"
    dominios_imagem = ["imovelweb", "imgar", "cloudfront", "akamai"]
    experimental = True

    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        base = (
            f"https://www.imovelweb.com.br/{CAMINHOS_TIPO[tipo]}-venda-"
            f"{cidade['slug']}-{cidade['uf'].lower()}"
        )
        if pagina <= 1:
            return f"{base}.html"
        return f"{base}-pagina-{pagina}.html"

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        if "imovelweb.com.br" not in low:
            return False
        if "-pagina-" in low:
            return False
        # Anúncios: /propriedades/<slug>-<digitos>.html
        return bool(re.search(r"/propriedades/.*-\d{6,}\.html", low))
