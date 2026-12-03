"""Funções de parsing de texto compartilhadas por todos os portais."""
import re
import unicodedata
from typing import Optional

FIELDS = [
    "id_imovel", "titulo", "descricao", "tipo_imovel", "finalidade",
    "preco_anunciado", "condominio", "iptu", "area_total_m2",
    "area_construida_m2", "quartos", "banheiros", "vagas_garagem",
    "bairro", "cidade", "estado", "endereco_texto", "latitude", "longitude",
    "anunciante", "fonte", "url_anuncio", "imagem_principal_url",
    "imagens_urls", "qtd_imagens", "data_coleta", "ativo",
    # Novos (coleta pela listagem). Ficam no fim para não deslocar as colunas
    # já existentes nos CSVs e tabelas.
    "preco_anterior", "data_publicacao",
]

CAMPOS_FLOAT = [
    "preco_anunciado", "preco_anterior", "condominio", "iptu", "area_total_m2",
    "area_construida_m2", "latitude", "longitude",
]


def clean_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def normalize_for_match(value) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFD", str(value).lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def safe_image_url(value) -> str:
    if not value:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ["url", "@id", "contentUrl", "src"]:
            if value.get(key):
                return str(value.get(key)).strip()
    return ""


def parse_price(text: str) -> Optional[float]:
    if not text:
        return None
    matches = re.findall(r"R\$\s*[\d\.\,]+", text, flags=re.IGNORECASE)
    if not matches:
        return None
    cleaned = re.sub(r"[^\d,\.]", "", matches[0])
    if not cleaned:
        return None
    cleaned = cleaned.replace(".", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


_RE_AREA = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s*m(?:²|2)(?!\w)", re.IGNORECASE)


def parse_area(text: str) -> Optional[float]:
    """Primeira área em m² no texto, respeitando o formato brasileiro.

    "1.200 m²" → 1200 (antes virava 1.2), "148m²" → 148, "360,5 m²" → 360.5.
    """
    if not text:
        return None
    match = _RE_AREA.search(str(text))
    if not match:
        return None
    inteiro = match.group(1).replace(".", "")
    decimal = match.group(2)
    try:
        return float(f"{inteiro}.{decimal}" if decimal else inteiro)
    except ValueError:
        return None


def parse_int(value) -> Optional[int]:
    """'3' → 3, '5+' → 5, '' → None."""
    if value is None:
        return None
    match = re.search(r"\d+", str(value))
    return int(match.group(0)) if match else None


def parse_int_feature(pattern: str, text: str) -> Optional[int]:
    if not text:
        return None
    match = re.search(pattern, text.lower())
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def parse_money_by_label(label: str, text: str) -> Optional[float]:
    match = re.search(rf"{label}\s*R\$\s*[\d\.\,]+", text, flags=re.IGNORECASE)
    if not match:
        return None
    return parse_price(match.group(0))


def extract_id_from_url(url: str) -> str:
    if not url:
        return ""
    match = re.search(r"-([0-9]{6,})$", url)
    if match:
        return match.group(1)
    match = re.search(r"([0-9]{6,})", url)
    if match:
        return match.group(1)
    return url


def extract_location_from_text(text: str, cidade: str, estado: str) -> tuple[str, str, str]:
    """Extrai bairro com fallback para a cidade/UF em execução."""
    bairro = ""
    if not text:
        return bairro, cidade, estado

    cidade_norm = normalize_for_match(cidade)
    estado_norm = normalize_for_match(estado)

    for line in (l.strip() for l in text.splitlines() if l.strip()):
        line_norm = normalize_for_match(line)
        if cidade_norm in line_norm and estado_norm in line_norm:
            partes = re.split(r",| - ", line)
            if partes:
                candidato = partes[0].strip()
                if candidato and cidade_norm not in normalize_for_match(candidato):
                    bairro = candidato
            break

    return bairro, cidade, estado


_LIXO_DESCRICAO = (
    "ir para o menu principal", "ir para o conteudo", "ir para o rodape",
    # banner de consórcio da OLX que o modo antigo capturava como descrição
    "consorcio facil e sem burocracia", "consorcio inteligente",
)


def descricao_valida(texto) -> bool:
    """False para vazio ou para texto de navegação capturado por engano."""
    norm = normalize_for_match(texto)[:200]
    return bool(norm) and not any(l in norm for l in _LIXO_DESCRICAO)
