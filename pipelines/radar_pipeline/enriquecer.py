"""Backfill: completa descrição, coordenadas e CEP dos anúncios já coletados.

A coleta diária só enriquece ~40 anúncios por execução (para continuar rápida).
Este comando percorre o histórico local e abre a página de cada anúncio ativo
que ainda não tem coordenadas ou descrição válida.

- Salva progresso a cada `checkpoint` anúncios: pode interromper (Ctrl+C) e
  rodar de novo — continua de onde parou, pois os já preenchidos são pulados.
- Atualiza o histórico E o CSV `full` mais recente do mesmo portal/tipo, então
  um `subir` logo depois já leva as coordenadas para o BigQuery.
- Para sozinho se muitos anúncios seguidos falharem (provável bloqueio).

Uso:
    python -m radar_pipeline enriquecer --portal olx --tipo casas --cidades boituva
    python -m radar_pipeline enriquecer --portal olx --tipo casas --limite 200
"""
import random
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from . import config
from .comum import parsing as p
from .comum.snapshot import get_row_unique_key, load_csv_rows, save_csv
from .portais import obter_portal
from .runner import _bloquear_recursos_pesados

CAMPOS = ("descricao", "latitude", "longitude", "endereco_texto")
MAX_FALHAS_SEGUIDAS = 8


def _precisa(row: dict) -> bool:
    ativo = str(row.get("ativo", "")).strip().lower() not in ("false", "0")
    sem_coord = str(row.get("latitude") or "").strip() == ""
    return ativo and (sem_coord or not p.descricao_valida(row.get("descricao")))


def _latest_full(prefixo: str) -> Path | None:
    arquivos = sorted(Path(config.OUTPUT_DIR).glob(f"{prefixo}_full_*.csv"))
    return arquivos[-1] if arquivos else None


def _aplicar(row: dict, detalhe: dict) -> tuple[bool, bool]:
    desc_ok = coord_ok = False
    if p.descricao_valida(detalhe.get("descricao")):
        row["descricao"] = detalhe["descricao"]
        desc_ok = True
    if detalhe.get("latitude") not in (None, "") and detalhe.get("longitude") not in (None, ""):
        row["latitude"], row["longitude"] = detalhe["latitude"], detalhe["longitude"]
        coord_ok = True
    if "CEP" in str(detalhe.get("endereco_texto") or ""):
        row["endereco_texto"] = detalhe["endereco_texto"]
    return desc_ok, coord_ok


def _salvar(historico, historico_csv, full_rows, full_csv, enriquecidos: dict) -> None:
    save_csv(historico, historico_csv)
    if full_csv and full_rows:
        for row in full_rows:
            novo = enriquecidos.get(get_row_unique_key(row))
            if novo:
                for campo in CAMPOS:
                    row[campo] = novo.get(campo)
        save_csv(full_rows, full_csv)


def enriquecer(
    portal_nome: str,
    tipo: str,
    cidades_slugs: list[str] | None = None,
    limite: int | None = None,
    headless: bool | None = None,
    checkpoint: int = 25,
) -> None:
    portal = obter_portal(portal_nome)
    cidades = config.cidades_por_slug(cidades_slugs)
    nomes = {c["nome"] for c in cidades}
    por_nome = {c["nome"]: c for c in cidades}
    headless = config.HEADLESS if headless is None else headless

    prefixo = portal.prefixo_arquivo(tipo)
    historico_csv = config.OUTPUT_DIR / f"{prefixo}_historico.csv"
    historico = load_csv_rows(historico_csv)
    full_csv = _latest_full(prefixo)
    full_rows = load_csv_rows(full_csv) if full_csv else []

    alvos = [r for r in historico if r.get("cidade") in nomes and _precisa(r) and r.get("url_anuncio")]
    if limite:
        alvos = alvos[:limite]
    total_cidade = sum(1 for r in historico if r.get("cidade") in nomes)
    print(
        f"Backfill {portal.nome}/{tipo}: {len(alvos)} anúncios a completar "
        f"(de {total_cidade} no histórico de {', '.join(sorted(nomes))})."
    )
    if not alvos:
        return
    print(f"Estimativa: ~{len(alvos) * 4.5 / 60:.0f} min. Pode interromper e retomar depois.\n")

    enriquecidos: dict[str, dict] = {}
    desc_ok = coord_ok = falhas_seguidas = 0
    inicio = time.monotonic()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            # headless "novo" (Chrome completo, sem janela): bem menos detectável
            # que o headless-shell antigo; dispensa Xvfb no container
            channel="chromium" if headless else None,
            args=["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage", "--no-sandbox",
                # container sem GPU: o headless novo tentava usá-la e a aba travava
                "--disable-gpu"],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="pt-BR",
            viewport={"width": 1440, "height": 900},
        )
        context.route("**/*", _bloquear_recursos_pesados)
        page = context.new_page()
        page.set_default_timeout(30000)

        try:
            for i, row in enumerate(alvos, start=1):
                try:
                    detalhe = portal.extrair_detalhe(
                        page, row["url_anuncio"], por_nome.get(row["cidade"], cidades[0]), tipo
                    )
                except Exception as e:  # noqa: BLE001
                    detalhe = None
                    print(f"  [{i}] erro: {e}")

                if detalhe:
                    d, c = _aplicar(row, detalhe)
                    desc_ok += d
                    coord_ok += c
                    if d or c:
                        enriquecidos[get_row_unique_key(row)] = row
                        falhas_seguidas = 0
                    else:
                        falhas_seguidas += 1
                else:
                    # Anúncio removido da OLX também cai aqui — não é bloqueio
                    # sozinho, mas muitos seguidos indicam que fomos barrados.
                    falhas_seguidas += 1

                if falhas_seguidas >= MAX_FALHAS_SEGUIDAS:
                    print(f"\n⚠️  {falhas_seguidas} falhas seguidas — provável bloqueio. Parando e salvando.")
                    portal.salvar_debug(page, f"debug_{portal.nome}_backfill_bloqueio")
                    break

                if i % checkpoint == 0 or i == len(alvos):
                    _salvar(historico, historico_csv, full_rows, full_csv, enriquecidos)
                    decorrido = time.monotonic() - inicio
                    restante = decorrido / i * (len(alvos) - i)
                    print(
                        f"  {i}/{len(alvos)} · coordenadas {coord_ok} · descrições {desc_ok} · "
                        f"{decorrido / 60:.1f} min · faltam ~{restante / 60:.0f} min",
                        flush=True,
                    )

                time.sleep(config.PAUSA_ENTRE_ANUNCIOS_S * random.uniform(0.5, 1.0))
        except KeyboardInterrupt:
            print("\nInterrompido — salvando progresso...")
        finally:
            _salvar(historico, historico_csv, full_rows, full_csv, enriquecidos)
            browser.close()

    print(
        f"\nBackfill concluído: coordenadas {coord_ok} · descrições {desc_ok} · "
        f"{(time.monotonic() - inicio) / 60:.1f} min"
    )
    if full_csv:
        print(f"Atualizado também: {full_csv.name} → rode `subir` para levar ao BigQuery.")
