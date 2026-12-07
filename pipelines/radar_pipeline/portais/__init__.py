from .base import PortalBase
from .chavesnamao import PortalChavesNaMao
from .imovelweb import PortalImovelweb
from .olx import PortalOlx
from .vivareal import PortalVivaReal
from .zapimoveis import PortalZapImoveis

PORTAIS: dict[str, type[PortalBase]] = {
    "olx": PortalOlx,
    "zapimoveis": PortalZapImoveis,
    "vivareal": PortalVivaReal,
    "imovelweb": PortalImovelweb,
    "chavesnamao": PortalChavesNaMao,
}


def obter_portal(nome: str) -> PortalBase:
    if nome not in PORTAIS:
        raise ValueError(f"Portal desconhecido: {nome}. Opções: {', '.join(PORTAIS)}")
    return PORTAIS[nome]()
