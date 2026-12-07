"""Regras de qualidade aplicadas a cada linha antes de salvar o CSV.

Duas saídas por linha:
- **descarte** (vai para o CSV de quarentena com o motivo): sem ID, sem preço,
  aluguel, preço fora de qualquer faixa plausível;
- **saneamento** (a linha segue, o campo suspeito vira vazio): área absurda,
  contagens impossíveis. Assim um "10m²" digitado errado não vira uma falsa
  oportunidade com preço/m² altíssimo de desconto.
"""
from collections import Counter

from .parsing import FIELDS

# Faixas plausíveis por tipo. Fora delas o anúncio quase sempre é erro de
# digitação, entrada/parcela no lugar do preço, ou imóvel de outra categoria.
# Chave: (tipo_imovel, finalidade). Aluguel é valor MENSAL.
FAIXAS = {
    ("casa", "venda"): {"preco": (20_000, 50_000_000), "area": (20, 10_000), "preco_m2": (150, 60_000)},
    ("apartamento", "venda"): {"preco": (40_000, 30_000_000), "area": (20, 2_000), "preco_m2": (500, 60_000)},
    ("terreno", "venda"): {"preco": (5_000, 100_000_000), "area": (40, 5_000_000), "preco_m2": (2, 30_000)},
    ("casa", "aluguel"): {"preco": (300, 100_000), "area": (20, 10_000), "preco_m2": (1, 500)},
    ("apartamento", "aluguel"): {"preco": (300, 60_000), "area": (15, 2_000), "preco_m2": (2, 500)},
}
_PADRAO = FAIXAS[("casa", "venda")]


def _num(valor):
    if valor in (None, "", "None"):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def validar(linhas: list[dict], finalidade: str = "venda") -> tuple[list[dict], list[dict], Counter]:
    """Retorna (válidas, quarentena, contadores de problemas)."""
    validas, quarentena = [], []
    problemas: Counter = Counter()

    for original in linhas:
        # Projeta no schema oficial: garante ordem de colunas = BigQuery e que
        # todo campo exista (o modo detalhe não preenche os campos novos).
        linha = {campo: original.get(campo) for campo in FIELDS}
        faixa = FAIXAS.get((str(linha.get("tipo_imovel") or ""), finalidade), _PADRAO)
        motivos = []

        if not str(linha.get("id_imovel") or "").strip():
            motivos.append("sem_id")
        if str(linha.get("finalidade") or finalidade) != finalidade:
            motivos.append(f"finalidade_{linha.get('finalidade')}")

        preco = _num(linha.get("preco_anunciado"))
        if preco is None:
            motivos.append("sem_preco")
        elif not faixa["preco"][0] <= preco <= faixa["preco"][1]:
            motivos.append("preco_fora_da_faixa")

        if motivos:
            linha["motivo_quarentena"] = ",".join(motivos)
            quarentena.append(linha)
            problemas.update(motivos)
            continue

        # ─── Saneamento: limpa o campo e mantém o anúncio ────────────────────
        area = _num(linha.get("area_total_m2"))
        if area is not None:
            area_ok = faixa["area"][0] <= area <= faixa["area"][1]
            preco_m2_ok = area_ok and faixa["preco_m2"][0] <= preco / area <= faixa["preco_m2"][1]
            if not (area_ok and preco_m2_ok):
                problemas["area_suspeita"] += 1
                linha["area_total_m2"] = None
                linha["area_construida_m2"] = None
        else:
            problemas["sem_area"] += 1

        for campo, maximo in (("quartos", 30), ("banheiros", 30), ("vagas_garagem", 50)):
            n = _num(linha.get(campo))
            if n is not None and not 0 <= n <= maximo:
                problemas[f"{campo}_suspeito"] += 1
                linha[campo] = None

        anterior = _num(linha.get("preco_anterior"))
        if anterior is not None and anterior <= preco:
            # "preço anterior" menor/igual ao atual não é queda de preço
            linha["preco_anterior"] = None

        if not str(linha.get("bairro") or "").strip():
            problemas["sem_bairro"] += 1

        validas.append(linha)

    return validas, quarentena, problemas
