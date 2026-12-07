"""Tabela de preços do plano montado pelo cliente (editável no /admin → Preços).

Preço mensal = Σ(preço do módulo por cidade) × nº de cidades
             − desconto de pacote (quando leva Aluguel + Venda)
             + usuários além dos incluídos × preço por usuário extra.

Fica em Firestore `config/precos`. Valores em centavos.
"""
from typing import Optional

from ..auth import MODULOS, _db

ROTULOS = {"aluguel": "Aluguel", "venda": "Venda"}

PADRAO = {
    "modulos": {"aluguel": 0, "venda": 0},  # centavos por cidade, por mês (0 = ainda não vende)
    "desconto_pacote_pct": 15,              # Aluguel + Venda juntos
    "usuarios_incluidos": 1,
    "preco_usuario_extra": 0,               # centavos por usuário além dos incluídos, por mês
    "max_cidades": 10,
    "max_usuarios": 30,
    "dias_avulso": 30,
}


def obter_tabela() -> dict:
    snap = _db().collection("config").document("precos").get()
    dados = snap.to_dict() if snap.exists else {}
    tabela = {**PADRAO, **(dados or {})}
    tabela["modulos"] = {**PADRAO["modulos"], **(tabela.get("modulos") or {})}
    return tabela


def salvar_tabela(dados: dict) -> dict:
    def inteiro(v, minimo=0, maximo=None):
        n = max(minimo, int(v or 0))
        return min(n, maximo) if maximo is not None else n

    limpo = {
        "modulos": {m: inteiro((dados.get("modulos") or {}).get(m)) for m in MODULOS},
        "desconto_pacote_pct": inteiro(dados.get("desconto_pacote_pct"), 0, 90),
        "usuarios_incluidos": inteiro(dados.get("usuarios_incluidos"), 1),
        "preco_usuario_extra": inteiro(dados.get("preco_usuario_extra")),
        "max_cidades": inteiro(dados.get("max_cidades"), 1, 100),
        "max_usuarios": inteiro(dados.get("max_usuarios"), 1, 500),
        "dias_avulso": inteiro(dados.get("dias_avulso"), 1, 365),
    }
    _db().collection("config").document("precos").set(limpo)
    return limpo


def normalizar(modulos: list[str], cidades: list[str], usuarios: int) -> tuple[list[str], list[str], int]:
    mods = [m for m in MODULOS if m in modulos]
    cids = sorted({str(c).strip() for c in cidades if str(c).strip()})
    return mods, cids, max(1, int(usuarios or 1))


def cotar(tabela: dict, modulos: list[str], n_cidades: int, usuarios: int) -> dict:
    """Detalha o preço mensal (centavos). Levanta ValueError se a escolha não é vendável."""
    if not modulos:
        raise ValueError("Escolha pelo menos um módulo.")
    if n_cidades < 1:
        raise ValueError("Escolha pelo menos uma cidade.")
    if n_cidades > tabela["max_cidades"]:
        raise ValueError(f"Até {tabela['max_cidades']} cidades por plano. Fale com a gente para mais.")
    if usuarios > tabela["max_usuarios"]:
        raise ValueError(f"Até {tabela['max_usuarios']} usuários por plano. Fale com a gente para mais.")
    por_cidade = {m: int(tabela["modulos"].get(m) or 0) for m in modulos}
    if any(v <= 0 for v in por_cidade.values()):
        raise ValueError("Este módulo ainda não está à venda.")
    subtotal = sum(por_cidade.values()) * n_cidades
    pct = tabela["desconto_pacote_pct"] if len(modulos) == len(MODULOS) else 0
    desconto = (subtotal * pct + 50) // 100  # arredonda meio centavo para cima, igual ao site (Math.round)
    extras = max(0, usuarios - tabela["usuarios_incluidos"])
    valor_usuarios = extras * int(tabela["preco_usuario_extra"] or 0)
    return {
        "por_cidade": por_cidade,
        "cidades": n_cidades,
        "subtotal_modulos": subtotal,
        "desconto_pct": pct,
        "desconto": desconto,
        "usuarios": usuarios,
        "usuarios_extras": extras,
        "valor_usuarios": valor_usuarios,
        "total": subtotal - desconto + valor_usuarios,
    }


def nome_plano(modulos: list[str], n_cidades: int, usuarios: int) -> str:
    """Ex.: 'Aluguel + Venda · 3 cidades · 5 usuários'."""
    partes = [" + ".join(ROTULOS[m] for m in modulos), f"{n_cidades} cidade{'s' if n_cidades > 1 else ''}"]
    if usuarios > 1:
        partes.append(f"{usuarios} usuários")
    return " · ".join(partes)


def chave_plano(modulos: list[str], cidades: list[str], usuarios: int) -> str:
    """Identifica a mesma configuração (renovação soma dias ao período atual)."""
    return f"{','.join(modulos)}|{','.join(cidades)}|{usuarios}"


def publico(tabela: Optional[dict] = None) -> dict:
    t = tabela or obter_tabela()
    return {k: t[k] for k in PADRAO}
