"""Configuração única do pipeline: cidades, tipos, GCP e execução.

Para adicionar uma cidade, inclua uma entrada em CIDADES.
Para ligar/desligar portais, edite PORTAIS_ATIVOS.
"""
import os
from pathlib import Path

# ─── GCP ──────────────────────────────────────────────────────────────────────
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "radar-imobiliario")
DATASET_ID = os.getenv("RADAR_DATASET", "real_estate")
BUCKET_NAME = os.getenv("RADAR_BUCKET", "real-estate-raw-dev")
PUBSUB_TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "radar-imoveis-topic")
ENABLE_PUBSUB = os.getenv("ENABLE_PUBSUB", "true").lower() == "true"

# ─── Execução ─────────────────────────────────────────────────────────────────
# headless=False é intencional: portais bloqueiam navegador headless com mais
# frequência. No WSL o WSLg mostra a janela; no Airflow local também funciona.
HEADLESS = os.getenv("RADAR_HEADLESS", "false").lower() == "true"
MAX_PAGINAS_POR_CIDADE = int(os.getenv("RADAR_MAX_PAGINAS", "10"))
MAX_ITENS_POR_CIDADE = int(os.getenv("RADAR_MAX_ITENS", "200"))
PAUSA_ENTRE_ANUNCIOS_S = float(os.getenv("RADAR_PAUSA_S", "2"))
# Coleta rápida (portais com dados na listagem)
PAUSA_ENTRE_PAGINAS_S = float(os.getenv("RADAR_PAUSA_PAGINAS_S", "2"))
# Na listagem cada página custa poucos segundos; vai até acabar a cidade
# (a OLX mostra 50 por página e para sozinha quando não há mais resultados).
MAX_PAGINAS_LISTAGEM = int(os.getenv("RADAR_MAX_PAGINAS_LISTAGEM", "50"))
# Portal que bloqueia por excesso de acessos (VivaReal): espera e tenta de
# novo antes de desistir da cidade.
ESPERA_BLOQUEIO_S = float(os.getenv("RADAR_ESPERA_BLOQUEIO_S", "300"))
ESPERAS_BLOQUEIO = int(os.getenv("RADAR_ESPERAS_BLOQUEIO", "2"))
# Quantos anúncios NOVOS por execução abrir para buscar a descrição completa.
# 0 = só listagem (mais rápido). Anúncios já conhecidos herdam do histórico.
MAX_DETALHES_NOVOS = int(os.getenv("RADAR_MAX_DETALHES", "40"))
# Abaixo desta fração do estoque ativo anterior, a coleta da cidade é tratada
# como incompleta e não gera remoções.
FRACAO_MINIMA_COLETA = float(os.getenv("RADAR_FRACAO_MINIMA", "0.6"))

# CSVs continuam saindo na pasta legada para manter compatibilidade com os
# scripts de upload existentes.
OUTPUT_DIR = Path(
    os.getenv(
        "RADAR_OUTPUT_DIR",
        str(Path(__file__).resolve().parent.parent / "coletores" / "output"),
    )
)

# ─── Cidades monitoradas ──────────────────────────────────────────────────────
# slug: usado nas URLs dos portais. olx_regiao: trecho do path da OLX.
CIDADES = [
    {"nome": "Boituva", "uf": "SP", "slug": "boituva", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Sorocaba", "uf": "SP", "slug": "sorocaba", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Itu", "uf": "SP", "slug": "itu", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Tatuí", "uf": "SP", "slug": "tatui", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Porto Feliz", "uf": "SP", "slug": "porto-feliz", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Cerquilho", "uf": "SP", "slug": "cerquilho", "olx_regiao": "estado-sp/regiao-de-sorocaba"},
    {"nome": "Lagarto", "uf": "SE", "slug": "lagarto", "olx_regiao": "estado-se/sergipe/outras-cidades"},
]

# Alvos de coleta: <categoria> (venda) ou <categoria>_aluguel.
# O nome do alvo define prefixo de arquivo, tabela de stage e pasta no GCS.
TIPOS = ["casas", "terrenos", "apartamentos", "casas_aluguel", "apartamentos_aluguel"]

# Alvos rodados pelo `full` e pela DAG (os novos entram quando validados).
TIPOS_ATIVOS = [
    t.strip()
    for t in os.getenv("RADAR_TIPOS_ATIVOS", "casas,terrenos").split(",")
    if t.strip()
]


def decompor_tipo(tipo: str) -> tuple[str, str]:
    """'casas_aluguel' → ('casas', 'aluguel'); 'terrenos' → ('terrenos', 'venda')."""
    if tipo.endswith("_aluguel"):
        return tipo[: -len("_aluguel")], "aluguel"
    return tipo, "venda"

# Portais rodados pelo comando `full` sem argumento e pela DAG do Airflow.
# Os novos portais começam desligados até os seletores serem validados.
PORTAIS_ATIVOS = [
    p.strip()
    for p in os.getenv("RADAR_PORTAIS_ATIVOS", "olx").split(",")
    if p.strip()
]


# Cidades grandes coletadas em dias alternados (slugs separados por vírgula).
# Usado no job do VivaReal: Sorocaba sozinha passa de mil páginas e o portal
# bloqueia. Nos dias de folga o histórico fica preservado (nada é removido).
CIDADES_ALTERNADAS = [
    c.strip() for c in os.getenv("RADAR_CIDADES_ALTERNADAS", "").split(",") if c.strip()
]


def cidades_do_dia(cidades: list[dict], hoje, alternadas: list[str] | None = None) -> tuple[list[dict], list[dict]]:
    """(cidades a coletar hoje, cidades de folga).

    Cidade alternada entra só nos dias pares (dia juliano) e vai para o FIM da
    lista: se o portal bloquear nela, as outras cidades já foram coletadas.
    """
    alternadas = CIDADES_ALTERNADAS if alternadas is None else alternadas
    dia_dela = hoje.toordinal() % 2 == 0
    fixas = [c for c in cidades if c["slug"] not in alternadas]
    grandes = [c for c in cidades if c["slug"] in alternadas]
    return (fixas + grandes, []) if dia_dela else (fixas, grandes)


def cidades_por_slug(slugs: list[str] | None) -> list[dict]:
    if not slugs:
        return CIDADES
    return [c for c in CIDADES if c["slug"] in slugs]
