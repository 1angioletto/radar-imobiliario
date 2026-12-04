"""Administração manual de planos (até o pagamento automático entrar).

    cd backend
    python -m app.admin liberar cliente@imobiliaria.com.br --plano "Imobiliária" \\
        --modulos venda,aluguel --dias 30
    python -m app.admin liberar investidor@gmail.com --modulos venda,aluguel \\
        --cidades Boituva,Sorocaba --ate 2027-01-31
    python -m app.admin ver cliente@imobiliaria.com.br
    python -m app.admin listar

Se o e-mail ainda não tem cadastro, grava um convite: o plano é aplicado
automaticamente quando a pessoa criar a conta.
Usa as credenciais do gcloud (Application Default Credentials).
"""
import argparse
from datetime import date, timedelta
from typing import Optional

import google.auth
from google.auth.transport.requests import AuthorizedSession

from .auth import MODULOS, _db
from .config import get_settings


def _uid_por_email(email: str) -> Optional[str]:
    """Procura o usuário no Identity Platform (API admin)."""
    credenciais, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    sessao = AuthorizedSession(credenciais)
    projeto = get_settings().project_id
    resp = sessao.post(
        f"https://identitytoolkit.googleapis.com/v1/projects/{projeto}/accounts:lookup",
        json={"email": [email]},
        headers={"x-goog-user-project": projeto},
        timeout=20,
    )
    resp.raise_for_status()
    usuarios = resp.json().get("users") or []
    return usuarios[0]["localId"] if usuarios else None


def liberar(email: str, plano: str, modulos: list[str], cidades: list[str], validade: Optional[date]) -> None:
    invalidos = set(modulos) - set(MODULOS)
    if invalidos:
        raise SystemExit(f"Módulos inválidos: {', '.join(invalidos)}. Opções: {', '.join(MODULOS)}")
    dados = {
        "plano": plano,
        "modulos": modulos,
        "cidades": cidades,
        "validade": validade.isoformat() if validade else None,
        "ativo": True,
    }
    email = email.strip().lower()
    uid = _uid_por_email(email)
    db = _db()
    if uid:
        db.collection("contas").document(uid).set({**dados, "email": email}, merge=True)
        print(f"Plano aplicado na conta de {email}: {plano} · {', '.join(modulos)}"
              f" · {', '.join(cidades) or 'todas as cidades'} · até {dados['validade'] or 'sem vencimento'}")
    else:
        db.collection("convites").document(email).set(dados)
        print(f"{email} ainda não tem cadastro: convite gravado, aplicado no primeiro acesso.")


def ver(email: str) -> None:
    email = email.strip().lower()
    uid = _uid_por_email(email)
    doc = _db().collection("contas").document(uid).get() if uid else None
    if doc is not None and doc.exists:
        print(doc.to_dict())
        return
    convite = _db().collection("convites").document(email).get()
    print({"convite": convite.to_dict()} if convite.exists else "Sem conta nem convite.")


def listar() -> None:
    for doc in _db().collection("contas").stream():
        d = doc.to_dict()
        print(f"{d.get('email') or doc.id:40} {d.get('plano', ''):18} {','.join(d.get('modulos', [])):15} até {d.get('validade') or '—'}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.admin")
    sub = parser.add_subparsers(dest="comando", required=True)
    pl = sub.add_parser("liberar", help="Aplica um plano a um e-mail")
    pl.add_argument("email")
    pl.add_argument("--plano", default="Profissional")
    pl.add_argument("--modulos", default="venda", help="Separados por vírgula: venda,aluguel")
    pl.add_argument("--cidades", default="", help="Separadas por vírgula (vazio = todas)")
    grupo = pl.add_mutually_exclusive_group()
    grupo.add_argument("--dias", type=int, help="Validade a partir de hoje")
    grupo.add_argument("--ate", type=date.fromisoformat, help="Validade até AAAA-MM-DD")
    pv = sub.add_parser("ver", help="Mostra a conta/convite de um e-mail")
    pv.add_argument("email")
    sub.add_parser("listar", help="Lista as contas")
    args = parser.parse_args()

    if args.comando == "liberar":
        validade = args.ate or (date.today() + timedelta(days=args.dias) if args.dias else None)
        liberar(
            args.email,
            args.plano,
            [m.strip() for m in args.modulos.split(",") if m.strip()],
            [c.strip() for c in args.cidades.split(",") if c.strip()],
            validade,
        )
    elif args.comando == "ver":
        ver(args.email)
    else:
        listar()


if __name__ == "__main__":
    main()
