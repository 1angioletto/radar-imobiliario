"""Extrai JSON embutido em páginas Next.js (App Router e Pages Router).

Portais modernos renderizam a listagem no servidor e mandam os dados junto no
HTML — em `self.__next_f.push([1, "..."])` (App Router / RSC) ou em
`<script id="__NEXT_DATA__">` (Pages Router). Ler isso é muito mais rápido e
confiável do que raspar o texto visível da página.
"""
import json
import re
from typing import Any, Iterator

_RE_FLIGHT = re.compile(r"self\.__next_f\.push\(\[1,(\".*?\")\]\)</script>", re.S)
_RE_NEXT_DATA = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S
)


def texto_flight(html: str) -> str:
    """Concatena os chunks RSC (`__next_f`) já decodificados."""
    partes = []
    for bruto in _RE_FLIGHT.findall(html):
        try:
            partes.append(json.loads(bruto))
        except json.JSONDecodeError:
            continue
    return "".join(partes)


def arrays_por_chave(texto: str, chave: str) -> Iterator[list]:
    """Decodifica cada array JSON que aparece como `"<chave>":[...]` no texto."""
    marcador = re.compile(rf'"{re.escape(chave)}"\s*:\s*\[')
    decoder = json.JSONDecoder()
    inicio = 0
    while True:
        m = marcador.search(texto, inicio)
        if not m:
            return
        abre = m.end() - 1
        try:
            valor, fim = decoder.raw_decode(texto, abre)
        except json.JSONDecodeError:
            inicio = abre + 1
            continue
        if isinstance(valor, list):
            yield valor
        inicio = fim


def _percorrer(obj: Any) -> Iterator[list]:
    if isinstance(obj, list):
        yield obj
        for item in obj:
            yield from _percorrer(item)
    elif isinstance(obj, dict):
        for valor in obj.values():
            yield from _percorrer(valor)


def objetos_com_campo(html: str, chave_lista: str, campo_id: str) -> list[dict]:
    """Retorna os objetos (dedup por `campo_id`) das listas `chave_lista`.

    Procura primeiro no payload RSC e, se não achar, no `__NEXT_DATA__`.
    """
    candidatos: list[list] = list(arrays_por_chave(texto_flight(html), chave_lista))

    if not candidatos:
        m = _RE_NEXT_DATA.search(html)
        if m:
            try:
                candidatos = [
                    lst for lst in _percorrer(json.loads(m.group(1)))
                    if any(isinstance(i, dict) and campo_id in i for i in lst)
                ]
            except json.JSONDecodeError:
                pass

    vistos, saida = set(), []
    for lista in candidatos:
        for item in lista:
            if isinstance(item, dict) and item.get(campo_id) is not None:
                chave = str(item[campo_id])
                if chave not in vistos:
                    vistos.add(chave)
                    saida.append(item)
    return saida
