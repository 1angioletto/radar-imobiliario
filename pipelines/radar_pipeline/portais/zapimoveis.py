"""Portal Zap Imóveis — EXPERIMENTAL.

⚠️ Os padrões de URL e filtros de link abaixo são um ponto de partida e
precisam ser validados rodando na sua máquina:
    python -m radar_pipeline coletar --portal zapimoveis --tipo casas --cidades boituva
Se a listagem vier vazia, confira os arquivos em debug/ e ajuste
`url_listagem` / `eh_link_anuncio`.
"""
import re

from .base import PortalBase

CAMINHOS_TIPO = {
    "casas": "casas",
    "terrenos": "terrenos-lotes-condominios",
}


class PortalZapImoveis(PortalBase):
    nome = "zapimoveis"
    fonte = "zapimoveis_playwright"
    dominios_imagem = ["zapimoveis", "vivareal", "resizedimgs", "grupozap", "cloudfront"]
    experimental = True

    def url_listagem(self, cidade: dict, tipo: str, pagina: int) -> str:
        base = (
            f"https://www.zapimoveis.com.br/venda/{CAMINHOS_TIPO[tipo]}/"
            f"{cidade['uf'].lower()}+{cidade['slug']}/"
        )
        if pagina <= 1:
            return base
        return f"{base}?pagina={pagina}"

    def eh_link_anuncio(self, url: str, cidade: dict, tipo: str) -> bool:
        low = url.lower()
        if "zapimoveis.com.br" not in low:
            return False
        # Anúncios do Zap seguem o padrão /imovel/<slug>-id-<digitos>/
        return bool(re.search(r"/imovel/.*id-\d+", low))
