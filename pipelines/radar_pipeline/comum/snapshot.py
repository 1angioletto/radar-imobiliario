"""Comparação de snapshots (novos/atualizados/removidos) e histórico em CSV.

Lógica portada dos coletores originais — comportamento idêntico.
"""
import csv
from pathlib import Path

from .parsing import CAMPOS_FLOAT, FIELDS

# Campos que mudam a cada execução sem o anúncio ter mudado. Antes entravam na
# comparação e TODO anúncio virava "atualizado" em toda coleta.
_IGNORAR_NA_COMPARACAO = {"data_coleta", "ativo"}
CAMPOS_COMPARACAO = [f for f in FIELDS if f not in _IGNORAR_NA_COMPARACAO]


def _norm_text(value) -> str:
    return "" if value is None else str(value).strip()


def _norm_float(value) -> str:
    if value in (None, "", "None"):
        return ""
    try:
        return f"{float(value):.6f}"
    except Exception:
        return str(value).strip()


def _esta_ativo(row: dict) -> bool:
    valor = _norm_text(row.get("ativo")).lower()
    return valor not in ("false", "0", "no", "nao", "não")


def get_row_unique_key(row: dict) -> str:
    id_imovel = _norm_text(row.get("id_imovel"))
    url = _norm_text(row.get("url_anuncio"))
    if id_imovel:
        return f"id::{id_imovel}"
    if url:
        return f"url::{url}"
    return ""


def build_comparison_signature(row: dict) -> str:
    parts = []
    for field in CAMPOS_COMPARACAO:
        if field in CAMPOS_FLOAT:
            parts.append(_norm_float(row.get(field)))
        else:
            parts.append(_norm_text(row.get(field)))
    return "||".join(parts)


def get_changed_fields(old_row: dict, new_row: dict) -> str:
    changed = []
    for field in CAMPOS_COMPARACAO:
        if field in CAMPOS_FLOAT:
            if _norm_float(old_row.get(field)) != _norm_float(new_row.get(field)):
                changed.append(field)
        elif _norm_text(old_row.get(field)) != _norm_text(new_row.get(field)):
            changed.append(field)
    return ", ".join(changed)


def save_csv(rows: list[dict], output_path: Path) -> None:
    if not rows:
        raise ValueError("Nenhum registro encontrado para exportar.")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        # União das colunas na ordem em que aparecem: o histórico mistura linhas
        # antigas (sem os campos novos) e atuais.
        fieldnames = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
        writer.writeheader()
        writer.writerows(rows)


def load_csv_rows(csv_path: Path) -> list[dict]:
    path = Path(csv_path)
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def herdar_campos(atuais: list[dict], anteriores: list[dict], campos: list[str]) -> int:
    """Preenche campos vazios das linhas atuais com o valor do histórico.

    A coleta pela listagem não traz descrição/coordenadas; sem isso o MERGE
    apagaria o que já foi obtido em execuções anteriores. Retorna quantas
    linhas herdaram algo.
    """
    indice = build_index(anteriores)
    herdadas = 0
    for linha in atuais:
        anterior = indice.get(get_row_unique_key(linha))
        if not anterior:
            continue
        mudou = False
        for campo in campos:
            if _norm_text(linha.get(campo)) == "" and _norm_text(anterior.get(campo)) != "":
                linha[campo] = anterior[campo]
                mudou = True
        herdadas += mudou
    return herdadas


def build_index(rows: list[dict]) -> dict[str, dict]:
    indexed = {}
    for row in rows:
        key = get_row_unique_key(row)
        if key:
            indexed[key] = row
    return indexed


def deduplicate_rows(rows: list[dict]) -> list[dict]:
    unique, seen = [], set()
    for row in rows:
        key = get_row_unique_key(row)
        if key and key not in seen:
            seen.add(key)
            unique.append(row)
    return unique


def _prepare_historical_row(row: dict, data_execucao: str) -> dict:
    historical = {field: row.get(field) for field in FIELDS}
    historical["ativo"] = True
    historical["data_primeira_captura"] = row.get("data_coleta")
    historical["data_ultima_captura"] = row.get("data_coleta")
    historical["data_ultima_execucao"] = data_execucao
    return historical


def _merge_historical(previous_rows, current_rows, removed_keys, data_execucao):
    previous_index = build_index(previous_rows)
    current_index = build_index(current_rows)
    merged = []

    for key in set(previous_index) | set(current_index):
        prev_row = previous_index.get(key)
        curr_row = current_index.get(key)

        if curr_row:
            if prev_row:
                row = {field: curr_row.get(field) for field in FIELDS}
                row["ativo"] = True
                row["data_primeira_captura"] = (
                    prev_row.get("data_primeira_captura")
                    or prev_row.get("data_coleta")
                    or curr_row.get("data_coleta")
                )
                row["data_ultima_captura"] = curr_row.get("data_coleta")
                row["data_ultima_execucao"] = data_execucao
            else:
                row = _prepare_historical_row(curr_row, data_execucao)
            merged.append(row)
        elif prev_row and key in removed_keys:
            row = dict(prev_row)
            row["ativo"] = False
            row["data_ultima_execucao"] = data_execucao
            merged.append(row)
        elif prev_row:
            # já estava inativo e não voltou: mantém como está
            merged.append(dict(prev_row))

    return deduplicate_rows(merged)


def compare_snapshots(previous_rows: list[dict], current_rows: list[dict], data_execucao: str):
    """Retorna (novos, atualizados, removidos, histórico_consolidado)."""
    previous_index = build_index(previous_rows)
    current_index = build_index(current_rows)
    # Anúncio já inativo no histórico não pode ser "removido" de novo a cada
    # execução; se reaparecer, conta como novo (reativado).
    ativos_antes = {k for k, r in previous_index.items() if _esta_ativo(r)}

    new_keys = set(current_index) - ativos_antes
    removed_keys = ativos_antes - set(current_index)
    common_keys = set(current_index) & ativos_antes

    new_rows, updated_rows, removed_rows = [], [], []

    for key in new_keys:
        row = dict(current_index[key])
        row.update(tipo_evento="novo", data_execucao=data_execucao)
        new_rows.append(row)

    for key in common_keys:
        old_row, new_row = previous_index[key], current_index[key]
        if build_comparison_signature(old_row) != build_comparison_signature(new_row):
            row = dict(new_row)
            row.update(
                tipo_evento="atualizado",
                data_execucao=data_execucao,
                campos_alterados=get_changed_fields(old_row, new_row),
            )
            updated_rows.append(row)

    for key in removed_keys:
        # Projeta somente os campos base: o histórico tem colunas extras que
        # não existem no schema de eventos do BigQuery.
        row = {field: previous_index[key].get(field) for field in FIELDS}
        row.update(tipo_evento="removido", data_execucao=data_execucao, ativo=False)
        removed_rows.append(row)

    historico = _merge_historical(previous_rows, current_rows, removed_keys, data_execucao)
    return new_rows, updated_rows, removed_rows, historico
