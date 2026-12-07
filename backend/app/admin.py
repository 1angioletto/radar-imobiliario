"""Administração pelo terminal (o painel /admin faz o mesmo pelo site).

    cd backend
    # plano do catálogo (Aluguel, Venda, Imobiliária, Investidor…)
    python -m app.admin plano cliente@imobiliaria.com.br imobiliaria --cidades Boituva,Sorocaba
    # plano personalizado
    python -m app.admin liberar investidor@gmail.com --modulos venda,aluguel --dias 30
    # papel de administrador (acesso ao painel /admin)
    python -m app.admin papel voce@email.com admin
    python -m app.admin ver cliente@imobiliaria.com.br
    python -m app.admin listar
    # público de campanha (pessoa, imobiliaria, corretor, investidor, sem) em CSV
    python -m app.admin listar --segmento pessoa --csv > publico_final.csv

Se o e-mail ainda não tem cadastro, grava um convite aplicado no 1º acesso.
Usa as credenciais do gcloud (Application Default Credentials).
"""
import argparse
from datetime import date, timedelta

import csv
import sys

from .auth import SEGMENTOS, _db
from .services import contas


def _lista(texto: str) -> list[str]:
    return [x.strip() for x in texto.split(",") if x.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.admin")
    sub = parser.add_subparsers(dest="comando", required=True)

    pp = sub.add_parser("plano", help="Aplica um plano do catálogo a um e-mail")
    pp.add_argument("email")
    pp.add_argument("plano_id", help="id no catálogo (ex.: venda, aluguel, imobiliaria, investidor)")
    pp.add_argument("--cidades", default="")
    pp.add_argument("--dias", type=int)

    pl = sub.add_parser("liberar", help="Aplica um plano personalizado a um e-mail")
    pl.add_argument("email")
    pl.add_argument("--plano", default="Personalizado")
    pl.add_argument("--modulos", default="venda", help="venda,aluguel")
    pl.add_argument("--cidades", default="", help="vazio = todas")
    grupo = pl.add_mutually_exclusive_group()
    grupo.add_argument("--dias", type=int)
    grupo.add_argument("--ate", type=date.fromisoformat, help="AAAA-MM-DD")

    pa = sub.add_parser("papel", help="Define o papel (cliente ou admin)")
    pa.add_argument("email")
    pa.add_argument("papel", choices=contas.PAPEIS)

    pv = sub.add_parser("ver", help="Mostra a conta/convite de um e-mail")
    pv.add_argument("email")
    pli = sub.add_parser("listar", help="Lista as contas")
    pli.add_argument("--segmento", default="", choices=["", "sem", *SEGMENTOS], help="filtra por segmento")
    pli.add_argument("--csv", action="store_true", help="saída em CSV (para campanhas)")
    sub.add_parser("planos", help="Lista o catálogo de planos")
    args = parser.parse_args()

    try:
        if args.comando == "plano":
            dados = contas.dados_de_plano(args.plano_id, _lista(args.cidades), args.dias)
            destino, r = contas.liberar_email(args.email, dados, por="terminal")
            print(f"{'Plano aplicado' if destino == 'conta' else 'Convite gravado'}: {args.email} · "
                  f"{r['plano']} · {', '.join(r['modulos'])} · {', '.join(r['cidades']) or 'todas as cidades'} · até {r['validade']}")
        elif args.comando == "liberar":
            validade = args.ate or (date.today() + timedelta(days=args.dias) if args.dias else None)
            dados = {"plano": args.plano, "modulos": _lista(args.modulos), "cidades": _lista(args.cidades),
                     "validade": validade.isoformat() if validade else None}
            destino, r = contas.liberar_email(args.email, dados, por="terminal")
            print(f"{'Plano aplicado' if destino == 'conta' else 'Convite gravado'}: {args.email} · "
                  f"{r['plano']} · {', '.join(r['modulos'])} · {', '.join(r['cidades']) or 'todas as cidades'} · "
                  f"até {r.get('validade') or 'sem vencimento'}")
        elif args.comando == "papel":
            uid = contas.uid_por_email(args.email)
            if not uid:
                raise SystemExit("Esse e-mail ainda não tem cadastro.")
            contas.atualizar_conta(uid, {"papel": args.papel}, por="terminal")
            print(f"{args.email} agora é {args.papel}.")
        elif args.comando == "ver":
            uid = contas.uid_por_email(args.email)
            doc = _db().collection("contas").document(uid).get() if uid else None
            if doc is not None and doc.exists:
                print(doc.to_dict())
            else:
                convite = _db().collection("convites").document(args.email.lower()).get()
                print({"convite": convite.to_dict()} if convite.exists else "Sem conta nem convite.")
        elif args.comando == "planos":
            for p in contas.listar_planos():
                cid = p["max_cidades"] or "todas"
                print(f"{p['id']:14} {p['nome']:14} {','.join(p['modulos']):14} cidades: {cid:<6} {p['dias']} dias  "
                      f"R$ {p['preco_centavos'] / 100:.2f}  {'' if p.get('ativo', True) else '(inativo)'}")
        else:
            usuarios = contas.listar_usuarios(segmento=args.segmento)
            if args.csv:
                campos = ["email", "segmento", "situacao", "plano", "modulos", "cidades", "criado_em", "ultimo_acesso"]
                w = csv.DictWriter(sys.stdout, fieldnames=campos, extrasaction="ignore")
                w.writeheader()
                for u in usuarios:
                    w.writerow({**u, "modulos": ",".join(u["modulos"]), "cidades": ",".join(u["cidades"])})
                return
            for u in usuarios:
                print(f"{u['email'] or u['uid']:40} {u['segmento'] or '—':12} {u['papel']:8} {u['plano'] or '':16} "
                      f"{','.join(u['modulos']):14} {u['situacao']:10} até {u['validade'] or '—'}")
    except ValueError as e:
        raise SystemExit(f"Erro: {e}") from e


if __name__ == "__main__":
    main()
