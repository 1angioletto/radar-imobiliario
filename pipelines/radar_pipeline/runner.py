"""Executa a coleta de um portal/tipo para as cidades configuradas.

Dois modos:
- **listagem** (portais com `coleta_por_listagem`, ex.: OLX): lê os anúncios
  estruturados de cada página de resultados (~50 por página). Abre a página
  do anúncio só para buscar a descrição de anúncios novos (limitado).
- **detalhe** (portais experimentais): coleta links e abre anúncio por anúncio.

Em ambos, as linhas passam pela validação (comum/validacao.py) antes de virar
CSV; o que for descartado vai para `<prefixo>_quarentena_<ts>.csv`.
"""
import random
import time
from collections import Counter
from datetime import datetime

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

from . import config
from .comum import parsing as p
from .comum.pubsub import publicar_lote
from .comum.snapshot import (
    build_index,
    compare_snapshots,
    deduplicate_rows,
    get_row_unique_key,
    herdar_campos,
    load_csv_rows,
    save_csv,
)
from .comum.validacao import validar
from .portais import obter_portal

# Campos que a listagem não traz e que herdamos do histórico quando já existem.
CAMPOS_HERDADOS = ["descricao", "latitude", "longitude", "endereco_texto", "area_construida_m2", "data_publicacao"]

_RECURSOS_BLOQUEADOS = {"image", "media", "font"}


def _bloquear_recursos_pesados(route) -> None:
    if route.request.resource_type in _RECURSOS_BLOQUEADOS:
        route.abort()
    else:
        route.continue_()


def _html_quando_pronto(page, marcador: str, timeout_ms: int = 15000) -> str:
    """Espera o marcador aparecer no HTML (em vez de esperas fixas longas)."""
    limite = time.monotonic() + timeout_ms / 1000
    html = ""
    while time.monotonic() < limite:
        try:
            html = page.content()
        except Exception:  # noqa: BLE001 — página ainda navegando
            html = ""
        if marcador in html:
            return html
        page.wait_for_timeout(700)
    return html


# ─── Modo listagem ────────────────────────────────────────────────────────────
def _rotulo_faixa(faixa: tuple | None) -> str:
    if not faixa:
        return ""
    lo, hi = faixa
    return f"R$ {lo:,}–{'∞' if hi is None else f'{hi:,}'}".replace(",", ".")


def _dividir_faixa(faixa: tuple) -> list[tuple] | None:
    """Divide uma faixa de preço em duas (None = estreita demais para dividir)."""
    lo, hi = faixa
    if hi is None:
        return [(lo, lo * 2), (lo * 2, None)] if lo > 0 else None
    if hi - lo <= 200:
        return None
    meio = round((lo + hi) / 2 / 100) * 100
    return [(lo, meio), (meio, hi)]


class PortalBloqueado(Exception):
    """O portal parou de entregar anúncios mesmo depois das esperas."""


def _abrir_listagem(portal, page, url: str, num: int, cidade: dict, tipo: str):
    """Abre uma página da listagem. Retorna (linhas, info, abriu, status)."""
    pagina, info, abriu, status = [], Counter(), False, None
    # Página vazia costuma ser carregamento intermediário (o 1º acesso numa
    # máquina nova às vezes vem assim): tenta de novo antes de desistir.
    for tentativa in range(1, 4):
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
            abriu = True
            status = resp.status if resp else None
        except PlaywrightTimeoutError:
            print(f"  p{num}: timeout ao abrir (tentativa {tentativa})")
            continue
        if status in (404, 403, 429):
            break
        html = _html_quando_pronto(page, portal.marcador_listagem)
        pagina, info = portal.extrair_anuncios_listagem(html, cidade, tipo)
        if info["brutos"] > 0 or info.get("total") == 0:
            break
        if tentativa < 3:
            print(f"  p{num}: página sem anúncios, tentando de novo ({tentativa}/3)")
            page.wait_for_timeout(4000 * tentativa)
    return pagina, info, abriu, status


def _bloqueada(abriu: bool, status, info: Counter) -> bool:
    """Portal com total conhecido: página vazia sem total 0 é bloqueio."""
    if status == 404:
        return False
    return not abriu or status in (403, 429) or (info["brutos"] == 0 and info.get("total") != 0)


def _paginar(
    portal, page, cidade: dict, tipo: str, max_pages: int, faixa: tuple | None,
    linhas: list[dict], ids: set[str], descartes: Counter, dividir_acima: int | None = None,
) -> str:
    """Pagina uma busca. Retorna 'fim', 'truncada', 'dividir' ou 'sem_pagina'."""
    rotulo = f" {_rotulo_faixa(faixa)}" if faixa else ""
    vistos_busca: set[str] = set()
    falhas_seguidas = 0

    for num in range(1, max_pages + 1):
        url = (
            portal.url_listagem(cidade, tipo, num, faixa) if faixa else portal.url_listagem(cidade, tipo, num)
        )
        inicio = time.monotonic()
        pagina, info, abriu, status = _abrir_listagem(portal, page, url, num, cidade, tipo)
        esperas = 0
        while portal.detecta_bloqueio and _bloqueada(abriu, status, info) and esperas < config.ESPERAS_BLOQUEIO:
            esperas += 1
            print(
                f"  p{num}{rotulo}: portal bloqueou (status {status}); esperando "
                f"{config.ESPERA_BLOQUEIO_S:.0f}s ({esperas}/{config.ESPERAS_BLOQUEIO})"
            )
            time.sleep(config.ESPERA_BLOQUEIO_S)
            pagina, info, abriu, status = _abrir_listagem(portal, page, url, num, cidade, tipo)
        if portal.detecta_bloqueio and _bloqueada(abriu, status, info):
            raise PortalBloqueado(f"{portal.nome} bloqueou em {cidade['nome']}{rotulo} p{num} (status {status})")
        if status == 404:
            if num == 1:
                print(f"  {cidade['nome']}{rotulo}: busca inexistente no {portal.nome} (404).")
                return "sem_pagina"
            return "fim"
        if not abriu:
            falhas_seguidas += 1
            if falhas_seguidas >= 2:
                return "fim"
            continue

        total = info.get("total")
        if num == 1 and dividir_acima and total and total > dividir_acima:
            print(f"  {cidade['nome']}{rotulo}: {total} anúncios (limite {dividir_acima}) → dividindo por preço.")
            return "dividir"

        novos_busca = [l for l in pagina if l["id_imovel"] not in vistos_busca]
        vistos_busca.update(l["id_imovel"] for l in novos_busca)
        novos = [l for l in novos_busca if l["id_imovel"] not in ids]
        ids.update(l["id_imovel"] for l in novos)
        linhas.extend(novos)
        descartes.update({k: v for k, v in info.items() if k not in ("brutos", "aproveitados", "total")})

        print(
            f"  p{num}{rotulo}: {info['brutos']} anúncios na página · {len(novos)} novos de "
            f"{cidade['nome']} · acumulado {len(linhas)}"
            + (f" · total da busca {total}" if total is not None and num == 1 else "")
            + f" · {time.monotonic() - inicio:.1f}s"
        )

        if total == 0:
            return "fim"
        if info["brutos"] == 0:
            portal.salvar_debug(page, f"debug_{portal.nome}_{cidade['slug']}_p{num}")
            falhas_seguidas += 1
            if falhas_seguidas >= 2:
                print("  Duas páginas sem anúncios (fim ou bloqueio). Encerrando.")
                return "fim"
            continue

        if num == 1 and not pagina and info["outra_cidade"] == info["brutos"]:
            print(
                f"  ⚠️  A URL de {cidade['nome']} devolveu só anúncios de OUTRAS cidades "
                "(o portal caiu na página da região). Confira `slug`/`olx_regiao` em config.py."
            )
            portal.salvar_debug(page, f"debug_{portal.nome}_{cidade['slug']}_regiao")
            return "fim"

        if not novos_busca:
            # Página só com anúncios repetidos/de vizinhas: acabou a busca.
            return "fim"
        if total is not None and num * portal.por_pagina >= total:
            return "fim"

        falhas_seguidas = 0
        time.sleep(config.PAUSA_ENTRE_PAGINAS_S * random.uniform(0.7, 1.4))

    # Chegou ao teto de páginas ainda trazendo anúncios novos: a busca tem mais
    # do que conseguimos ver.
    print(f"  ⚠️  {cidade['nome']}{rotulo}: teto de {max_pages} páginas atingido (lista truncada).")
    return "truncada"


def _coletar_por_listagem(
    portal, page, cidade: dict, tipo: str, max_pages: int, truncadas: set | None = None
) -> list[dict]:
    """Coleta a cidade pela listagem; divide por faixa de preço quando o portal
    limita a quantidade de páginas por busca (VivaReal: 50 × 30 anúncios).

    Cidade truncada (alguma busca bateu no teto) não gera removidos: os anúncios
    na "borda" mudam todo dia, então quem não apareceu NÃO saiu do mercado.
    """
    linhas: list[dict] = []
    ids: set[str] = set()
    descartes: Counter = Counter()
    max_pages = min(max_pages, portal.max_paginas or max_pages)
    limite = max_pages * portal.por_pagina if portal.suporta_faixa_preco else None

    pendentes: list[tuple | None] = [None]
    truncada = False
    while pendentes:
        faixa = pendentes.pop(0)
        divisivel = faixa is None or _dividir_faixa(faixa) is not None
        r = _paginar(
            portal, page, cidade, tipo, max_pages, faixa, linhas, ids, descartes,
            dividir_acima=limite if divisivel else None,
        )
        if r == "dividir":
            if faixa is None:
                cortes = portal.faixas_iniciais(tipo)
                novas = list(zip(cortes[:-1], cortes[1:]))
            else:
                novas = _dividir_faixa(faixa)
            pendentes = novas + pendentes
        elif r == "truncada":
            truncada = True

    if truncada and truncadas is not None:
        truncadas.add(cidade["nome"])
    if descartes:
        print(f"  Descartados na listagem: {dict(descartes)}")
    return linhas


def _enriquecer_novos(portal, page, linhas: list[dict], conhecidos: set[str], cidades: list[dict], tipo: str, nova_aba=None) -> int:
    """Abre a página do anúncio para buscar descrição, coordenadas e CEP.

    Prioridade: anúncios novos; com a sobra do limite, anúncios já conhecidos
    que ainda não têm coordenadas ou têm descrição inválida (backfill gradual).
    """
    limite = config.MAX_DETALHES_NOVOS
    if limite <= 0:
        return 0
    por_nome = {c["nome"]: c for c in cidades}

    def precisa(l):
        return not p.descricao_valida(l.get("descricao")) or l.get("latitude") in (None, "")

    novos = [l for l in linhas if get_row_unique_key(l) not in conhecidos and precisa(l)]
    antigos = [l for l in linhas if get_row_unique_key(l) in conhecidos and precisa(l)]
    alvos = (novos + antigos)[:limite]
    if not alvos:
        return 0

    print(
        f"\nEnriquecendo {len(alvos)} anúncios ({min(len(novos), limite)} novos, "
        f"{len(alvos) - min(len(novos), limite)} antigos sem coordenadas)..."
    )
    desc_ok = coord_ok = 0
    for i, linha in enumerate(alvos, start=1):
        # aba nova a cada 100 anúncios (memória do Chromium no container)
        if nova_aba and i > 1 and i % 100 == 1:
            page.close()
            page = nova_aba()
        try:
            detalhe = portal.extrair_detalhe(
                page, linha["url_anuncio"], por_nome.get(linha["cidade"], cidades[0]), tipo
            )
        except Exception as e:  # noqa: BLE001
            print(f"  [{i}/{len(alvos)}] erro: {e}")
            if nova_aba and "crash" in str(e).lower():
                try:
                    page.close()
                except Exception:  # noqa: BLE001
                    pass
                page = nova_aba()
            continue
        if not detalhe:
            continue
        if p.descricao_valida(detalhe.get("descricao")):
            linha["descricao"] = detalhe["descricao"]
            desc_ok += 1
        if detalhe.get("latitude") not in (None, "") and detalhe.get("longitude") not in (None, ""):
            linha["latitude"], linha["longitude"] = detalhe["latitude"], detalhe["longitude"]
            coord_ok += 1
        if detalhe.get("data_publicacao") and not linha.get("data_publicacao"):
            linha["data_publicacao"] = detalhe["data_publicacao"]
        if "CEP" in str(detalhe.get("endereco_texto") or ""):
            linha["endereco_texto"] = detalhe["endereco_texto"]
        time.sleep(config.PAUSA_ENTRE_ANUNCIOS_S * random.uniform(0.5, 1.0))
    print(f"Enriquecidos: descrição {desc_ok}/{len(alvos)} · coordenadas {coord_ok}/{len(alvos)}")
    return desc_ok


# ─── Modo detalhe (legado / portais experimentais) ───────────────────────────
def _coletar_links_paginados(portal, page, cidade: dict, tipo: str, max_pages: int) -> list[str]:
    todos, seen = [], set()
    paginas_vazias = 0

    for num in range(1, max_pages + 1):
        url = portal.url_listagem(cidade, tipo, num)
        print(f"\n[{portal.nome}/{cidade['slug']}] Página {num}/{max_pages}: {url}")

        try:
            page.goto(url, wait_until="commit", timeout=90000)
            page.wait_for_timeout(5000)
            portal.aceitar_cookies(page)
        except PlaywrightTimeoutError:
            print("Timeout ao abrir a listagem. Pulando página.")
            continue

        links = portal.coletar_links(page, cidade, tipo)
        if not links:
            paginas_vazias += 1
            portal.salvar_debug(page, f"debug_{portal.nome}_{cidade['slug']}_p{num}")
            if paginas_vazias >= 2:
                print("Duas páginas seguidas sem anúncios. Encerrando paginação.")
                break
            continue

        paginas_vazias = 0
        novos = 0
        for link in links:
            if link not in seen:
                seen.add(link)
                todos.append(link)
                novos += 1
        print(f"Links novos: {novos} · acumulado: {len(todos)}")

    return todos


def _coletar_por_detalhe(portal, page, cidade: dict, tipo: str) -> list[dict]:
    links = _coletar_links_paginados(portal, page, cidade, tipo, config.MAX_PAGINAS_POR_CIDADE)
    rows = []
    limite = config.MAX_ITENS_POR_CIDADE
    for i, url in enumerate(links[:limite], start=1):
        try:
            print(f"[{cidade['slug']} {i}/{min(len(links), limite)}] {url}")
            detail = portal.extrair_detalhe(page, url, cidade, tipo)
            if detail:
                detail["cidade"] = cidade["nome"]
                detail["estado"] = cidade["uf"]
                rows.append(detail)
            time.sleep(config.PAUSA_ENTRE_ANUNCIOS_S)
        except Exception as e:  # noqa: BLE001
            print(f"Erro ao coletar {url}: {e}")
    return rows


# ─── Orquestração ────────────────────────────────────────────────────────────
def dividir_historico(
    historico: list[dict],
    atuais: list[dict],
    fracao_minima: float,
    truncadas: set | frozenset = frozenset(),
    dias_recentes: int = 14,
    hoje: str | None = None,
):
    """Separa o histórico em (comparar, preservar, cidades_incompletas).

    Cidade incompleta = só os anúncios vistos agora entram na comparação, então
    ninguém dela é marcado como removido (senão viram "vendas" falsas):
    - voltou com menos de `fracao_minima` do estoque ativo RECENTE (visto nos
      últimos `dias_recentes` dias; dados velhos não servem de régua), ou
    - bateu no teto de páginas (`truncadas`).
    """
    from datetime import date, timedelta

    corte = (date.fromisoformat(hoje) if hoje else date.today()) - timedelta(days=dias_recentes)
    atuais_por_cidade = Counter(r.get("cidade") for r in atuais)
    ativos_antes = Counter(
        r.get("cidade")
        for r in historico
        if str(r.get("ativo")).lower() != "false"
        and str(r.get("data_ultima_captura") or r.get("data_coleta") or "")[:10] >= corte.isoformat()
    )
    incompletas = {
        c: (n, ativos_antes[c])
        for c, n in atuais_por_cidade.items()
        if c in truncadas or (ativos_antes[c] >= 10 and n < fracao_minima * ativos_antes[c])
    }
    chaves_atuais = {get_row_unique_key(r) for r in atuais}
    comparar = [
        r for r in historico
        if r.get("cidade") in atuais_por_cidade
        and (r.get("cidade") not in incompletas or get_row_unique_key(r) in chaves_atuais)
    ]
    usados = {id(r) for r in comparar}
    preservar = [r for r in historico if id(r) not in usados]
    return comparar, preservar, incompletas



def coletar(
    portal_nome: str,
    tipo: str,
    cidades_slugs: list[str] | None = None,
    headless: bool | None = None,
) -> None:
    portal = obter_portal(portal_nome)
    cidades = config.cidades_por_slug(cidades_slugs)
    if not cidades_slugs:  # --cidades explícito ignora a alternância
        cidades, folga = config.cidades_do_dia(cidades, datetime.now().date())
        if folga:
            print(f"Dia de folga (coleta em dias alternados): {', '.join(c['nome'] for c in folga)}")
    headless = config.HEADLESS if headless is None else headless
    modo = "listagem" if portal.coleta_por_listagem else "detalhe"

    if portal.experimental:
        print(
            f"⚠️  Portal {portal.nome} é EXPERIMENTAL: seletores ainda não validados. "
            "Se a coleta vier vazia, confira a pasta debug/ e ajuste o adapter."
        )

    prefixo = portal.prefixo_arquivo(tipo)
    historico_csv = config.OUTPUT_DIR / f"{prefixo}_historico.csv"
    historico_completo = load_csv_rows(historico_csv)
    conhecidos = set(build_index(historico_completo))

    ts_execucao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ts_arquivo = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    inicio_total = time.monotonic()

    all_rows: list[dict] = []
    truncadas: set[str] = set()  # cidades que bateram no teto de páginas

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            # headless "novo" (Chrome completo, sem janela): bem menos detectável
            # que o headless-shell antigo; dispensa Xvfb no container
            channel="chromium" if headless else None,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                # container sem GPU: o headless novo tentava usá-la e a aba travava
                "--disable-gpu",
            ],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="pt-BR",
            viewport={"width": 1440, "height": 900},
        )
        if modo == "listagem":
            # Os dados vêm no HTML; imagens/fontes/vídeos só gastam banda e tempo.
            context.route("**/*", _bloquear_recursos_pesados)
        def nova_aba():
            aba = context.new_page()
            aba.set_default_timeout(30000)
            return aba

        page = nova_aba()

        bloqueio = None
        for cidade in cidades:
            if bloqueio:
                print(f"Pulando {cidade['nome']}: {portal.nome} bloqueado nesta execução.")
                continue
            print("\n" + "#" * 78)
            print(f"Coleta {portal.nome} · {tipo} · {cidade['nome']}/{cidade['uf']} · modo {modo}")
            print("#" * 78)
            inicio = time.monotonic()

            # Aba nova por cidade: milhares de páginas na mesma aba acumulam
            # memória e o Chromium chega a travar ("Page crashed") no container.
            page.close()
            page = nova_aba()
            rows_cidade = []
            for tentativa in (1, 2):
                try:
                    if modo == "listagem":
                        rows_cidade = _coletar_por_listagem(
                            portal, page, cidade, tipo, config.MAX_PAGINAS_LISTAGEM, truncadas
                        )
                    else:
                        rows_cidade = _coletar_por_detalhe(portal, page, cidade, tipo)
                    break
                except Exception as e:  # noqa: BLE001
                    if isinstance(e, PortalBloqueado):
                        # Cidade pela metade distorce as medianas (as faixas de
                        # preço vêm da mais barata para a mais cara): descarta.
                        print(f"  ⛔ {e}. {cidade['nome']} descartada nesta execução (histórico preservado).")
                        bloqueio, rows_cidade = str(e), []
                        break
                    if "crash" not in str(e).lower() or tentativa == 2:
                        raise
                    print(f"  ⚠️  Aba travou em {cidade['nome']} ({e}); reabrindo e tentando de novo.")
                    try:
                        page.close()
                    except Exception:  # noqa: BLE001
                        pass
                    page = nova_aba()

            rows_cidade = deduplicate_rows(rows_cidade)
            all_rows.extend(rows_cidade)
            print(
                f"Registros em {cidade['nome']}: {len(rows_cidade)} "
                f"({time.monotonic() - inicio:.0f}s)"
            )

        current_rows = deduplicate_rows(all_rows)
        herdadas = herdar_campos(current_rows, historico_completo, CAMPOS_HERDADOS)
        if herdadas:
            print(f"\n{herdadas} anúncios já conhecidos herdaram descrição/coords do histórico.")
        if modo == "listagem" and not bloqueio:
            page.close()
            page = nova_aba()
            _enriquecer_novos(portal, page, current_rows, conhecidos, cidades, tipo, nova_aba)

        browser.close()

    current_rows, quarentena, problemas = validar(current_rows, config.decompor_tipo(tipo)[1])
    out = config.OUTPUT_DIR
    if quarentena:
        save_csv(quarentena, out / f"{prefixo}_quarentena_{ts_arquivo}.csv")
    print(
        f"\nQualidade: {len(current_rows)} válidos · {len(quarentena)} em quarentena · "
        f"problemas: {dict(problemas) or 'nenhum'}"
    )

    if not current_rows:
        print("Nenhum registro válido nesta execução.")
        return

    publicar_lote(current_rows)

    # Só compara com o histórico das cidades que retornaram dados. Cidade que
    # falhou (bloqueio, timeout, coleta parcial via --cidades) não pode ter
    # todos os anúncios marcados como "removidos".
    previous_rows, historico_outras_cidades, incompletas = dividir_historico(
        historico_completo, current_rows, config.FRACAO_MINIMA_COLETA, truncadas
    )
    if incompletas:
        print(
            "⚠️  Coleta incompleta (nada marcado como removido): "
            + ", ".join(f"{c} {v[0]}/{v[1]}" for c, v in sorted(incompletas.items()))
        )
    atuais_por_cidade = Counter(r.get("cidade") for r in current_rows)
    sem_dados = [c["nome"] for c in cidades if c["nome"] not in atuais_por_cidade]
    if sem_dados:
        print(f"Sem dados (histórico preservado, nada marcado como removido): {', '.join(sem_dados)}")

    novos, atualizados, removidos, historico = compare_snapshots(
        previous_rows, current_rows, ts_execucao
    )

    save_csv(current_rows, out / f"{prefixo}_full_{ts_arquivo}.csv")
    print(f"Full: {len(current_rows)} registros")

    for rows, sufixo in [(novos, "novos"), (atualizados, "atualizados"), (removidos, "removidos")]:
        if rows:
            save_csv(rows, out / f"{prefixo}_{sufixo}_{ts_arquivo}.csv")
            print(f"{sufixo.capitalize()}: {len(rows)}")

    if historico:
        historico_final = historico + historico_outras_cidades
        save_csv(historico_final, historico_csv)
        print(f"Histórico consolidado: {len(historico_final)} registros em {historico_csv}")

    print(f"\nTempo total: {(time.monotonic() - inicio_total) / 60:.1f} min")
