"""CLI do pipeline.

Exemplos:
    python -m radar_pipeline coletar --portal olx --tipo casas
    python -m radar_pipeline coletar --portal zapimoveis --tipo casas --cidades boituva
    python -m radar_pipeline subir --portal olx --tipo casas
    python -m radar_pipeline enriquecer --portal olx --tipo casas --cidades boituva
    python -m radar_pipeline materializar
    python -m radar_pipeline full                     # portais ativos × tipos
    python -m radar_pipeline full --portal olx --tipo terrenos
    python -m radar_pipeline coletar --portal olx --tipo casas_aluguel   # aluguel
"""
import argparse

from . import config
from .portais import PORTAIS


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="radar_pipeline")
    sub = parser.add_subparsers(dest="comando", required=True)

    def add_alvo(p, portal_obrigatorio=True):
        p.add_argument(
            "--portal", choices=list(PORTAIS), required=portal_obrigatorio, default=None
        )
        p.add_argument("--tipo", choices=config.TIPOS, required=portal_obrigatorio, default=None)

    pc = sub.add_parser("coletar", help="Roda o scraper de um portal/tipo")
    add_alvo(pc)
    pc.add_argument("--cidades", help="Slugs separados por vírgula (default: todas)")
    pc.add_argument("--headless", action="store_true", help="Navegador sem janela")

    ps = sub.add_parser("subir", help="Carrega o CSV mais recente no BigQuery")
    add_alvo(ps)
    ps.add_argument(
        "--historico", action="store_true",
        help="Carrega o histórico local completo (ativos + inativos); uso único/retroativo",
    )

    sub.add_parser("materializar", help="Rematerializa a tb_oportunidades_web")

    pe = sub.add_parser(
        "enriquecer", help="Backfill de descrição/coordenadas/CEP dos anúncios do histórico"
    )
    add_alvo(pe)
    pe.add_argument("--cidades", help="Slugs separados por vírgula (default: todas)")
    pe.add_argument("--limite", type=int, help="Máximo de anúncios nesta execução")
    pe.add_argument("--headless", action="store_true")

    pf = sub.add_parser("full", help="coletar → subir (→ materializar no final)")
    add_alvo(pf, portal_obrigatorio=False)
    pf.add_argument("--cidades", help="Slugs separados por vírgula")
    pf.add_argument("--headless", action="store_true")
    pf.add_argument("--sem-materializar", action="store_true")

    return parser


def main() -> None:
    args = _parser().parse_args()

    if args.comando == "coletar":
        from .runner import coletar

        cidades = args.cidades.split(",") if args.cidades else None
        coletar(args.portal, args.tipo, cidades, headless=args.headless or None)

    elif args.comando == "subir":
        from .upload import subir, subir_historico

        if args.historico:
            subir_historico(args.portal, args.tipo)
        else:
            subir(args.portal, args.tipo)

    elif args.comando == "enriquecer":
        from .enriquecer import enriquecer

        cidades = args.cidades.split(",") if args.cidades else None
        enriquecer(args.portal, args.tipo, cidades, limite=args.limite, headless=args.headless or None)

    elif args.comando == "materializar":
        from .materializar import materializar

        materializar()

    elif args.comando == "full":
        from .materializar import materializar
        from .runner import coletar
        from .upload import subir

        from . import estado

        portais = [args.portal] if args.portal else config.PORTAIS_ATIVOS
        tipos = [args.tipo] if args.tipo else config.TIPOS_ATIVOS
        cidades = args.cidades.split(",") if args.cidades else None

        estado.baixar()
        falhas = []
        for portal in portais:
            for tipo in tipos:
                print(f"\n### FULL: {portal} · {tipo} ###", flush=True)
                # Um alvo com problema (bloqueio, timeout) não derruba os outros
                try:
                    coletar(portal, tipo, cidades, headless=args.headless or None)
                    subir(portal, tipo)
                except Exception as e:  # noqa: BLE001
                    print(f"### FALHA {portal} · {tipo}: {type(e).__name__}: {e}", flush=True)
                    falhas.append(f"{portal}/{tipo}")
                finally:
                    estado.enviar()  # salva o progresso mesmo se o próximo alvo falhar

        if not args.sem_materializar:
            materializar()

        if falhas:
            print(f"\n### Concluído com falhas em: {', '.join(falhas)}")
            raise SystemExit(1)
        print("\n### Concluído sem falhas")


if __name__ == "__main__":
    main()
