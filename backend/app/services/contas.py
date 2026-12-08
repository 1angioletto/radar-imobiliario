"""Contas, convites e catálogo de planos (Firestore + Identity Platform).

Usado pelo painel /admin (API) e pelo comando `python -m app.admin`.

Coleções no Firestore:
- contas/{uid}     plano aplicado a um usuário cadastrado
- convites/{email} plano pré-liberado para quem ainda não se cadastrou
- planos/{id}      catálogo do que se vende (módulos, cidades, duração, preço)
"""
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Optional

import google.auth
from google.auth.transport.requests import AuthorizedSession

from ..auth import MODULOS, SEGMENTOS, _db
from ..config import get_settings

PAPEIS = ("cliente", "admin")

# Catálogo inicial (gravado no Firestore na 1ª leitura; depois editável no painel)
PLANOS_PADRAO = {
    "aluguel": {"nome": "Aluguel", "modulos": ["aluguel"], "max_cidades": 1, "dias": 30,
                "preco_centavos": 0, "descricao": "Valores de aluguel e termômetro de locação de 1 cidade.", "ativo": True, "ordem": 1},
    "venda": {"nome": "Venda", "modulos": ["venda"], "max_cidades": 1, "dias": 30,
              "preco_centavos": 0, "descricao": "Oportunidades de compra e termômetro de 1 cidade.", "ativo": True, "ordem": 2},
    "imobiliaria": {"nome": "Imobiliária", "modulos": ["venda", "aluguel"], "max_cidades": 3, "dias": 30,
                    "preco_centavos": 0, "descricao": "Venda e aluguel em até 3 cidades.", "ativo": True, "ordem": 3},
    "investidor": {"nome": "Investidor", "modulos": ["venda", "aluguel"], "max_cidades": 0, "dias": 30,
                   "preco_centavos": 0, "descricao": "Tudo, todas as cidades, com rentabilidade.", "ativo": True, "ordem": 4},
}


def _hoje() -> date:
    return date.today()


def _iso(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return str(v)[:10]


# ─── Identity Platform (lista de cadastros) ──────────────────────────────────
@lru_cache(maxsize=1)
def _sessao() -> AuthorizedSession:
    credenciais, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return AuthorizedSession(credenciais)


def _identity(metodo: str, caminho: str, **kw) -> dict:
    projeto = get_settings().project_id
    resp = _sessao().request(
        metodo,
        f"https://identitytoolkit.googleapis.com/v1/projects/{projeto}/{caminho}",
        headers={"x-goog-user-project": projeto},
        timeout=20,
        **kw,
    )
    resp.raise_for_status()
    return resp.json()


def uid_por_email(email: str) -> Optional[str]:
    usuarios = _identity("POST", "accounts:lookup", json={"email": [email.strip().lower()]}).get("users") or []
    return usuarios[0]["localId"] if usuarios else None


def cadastros() -> dict[str, dict]:
    """uid → {email, criado_em, ultimo_acesso} de todos os cadastros."""
    saida, token = {}, None
    while True:
        params = {"maxResults": 1000, **({"nextPageToken": token} if token else {})}
        dados = _identity("GET", "accounts:batchGet", params=params)
        for u in dados.get("users", []):
            ms = lambda k: datetime.fromtimestamp(int(u[k]) / 1000, tz=timezone.utc).isoformat() if u.get(k) else None
            saida[u["localId"]] = {
                "email": u.get("email"),
                "criado_em": ms("createdAt"),
                "ultimo_acesso": ms("lastLoginAt"),
                "desativado_login": u.get("disabled", False),
            }
        token = dados.get("nextPageToken")
        if not token:
            return saida


# ─── Catálogo de planos ──────────────────────────────────────────────────────
def listar_planos(incluir_inativos: bool = True) -> list[dict]:
    db = _db()
    docs = {d.id: d.to_dict() for d in db.collection("planos").stream()}
    if not docs:  # 1º uso: grava o catálogo padrão
        for pid, dados in PLANOS_PADRAO.items():
            db.collection("planos").document(pid).set(dados)
        docs = dict(PLANOS_PADRAO)
    planos = [{"id": pid, **d} for pid, d in docs.items() if incluir_inativos or d.get("ativo", True)]
    return sorted(planos, key=lambda p: (p.get("ordem", 99), p.get("nome", "")))


def salvar_plano(pid: str, dados: dict) -> dict:
    modulos = [m for m in dados.get("modulos", []) if m in MODULOS]
    if not modulos:
        raise ValueError("Escolha pelo menos um módulo.")
    limpo = {
        "nome": str(dados.get("nome") or pid).strip()[:60],
        "modulos": modulos,
        "max_cidades": max(0, int(dados.get("max_cidades") or 0)),
        "dias": max(1, int(dados.get("dias") or 30)),
        "preco_centavos": max(0, int(dados.get("preco_centavos") or 0)),
        "descricao": str(dados.get("descricao") or "")[:300],
        "ativo": bool(dados.get("ativo", True)),
        "ordem": int(dados.get("ordem") or 99),
    }
    _db().collection("planos").document(pid).set(limpo)
    return {"id": pid, **limpo}


def obter_plano(pid: str) -> dict:
    doc = _db().collection("planos").document(pid).get()
    if not doc.exists:
        plano = PLANOS_PADRAO.get(pid)
        if not plano:
            raise ValueError(f"Plano '{pid}' não existe.")
        return {"id": pid, **plano}
    return {"id": pid, **doc.to_dict()}


def dados_de_plano(pid: str, cidades: list[str], dias: Optional[int] = None) -> dict:
    """Converte um plano do catálogo nos campos da conta (valida limite de cidades)."""
    plano = obter_plano(pid)
    limite = plano.get("max_cidades", 0)
    if limite and len(cidades) > limite:
        raise ValueError(f"O plano {plano['nome']} permite até {limite} cidade(s).")
    if limite and not cidades:
        raise ValueError(f"Escolha a(s) cidade(s) do plano {plano['nome']} (até {limite}).")
    return {
        "plano": plano["nome"],
        "plano_id": pid,
        "modulos": plano["modulos"],
        "cidades": cidades if limite else [],
        "validade": (_hoje() + timedelta(days=dias or plano["dias"])).isoformat(),
    }


# ─── Contas e convites ───────────────────────────────────────────────────────
def _validar(dados: dict) -> dict:
    limpo: dict = {}
    if "plano" in dados:
        limpo["plano"] = str(dados["plano"]).strip()[:60] or "Personalizado"
    if "plano_id" in dados:
        limpo["plano_id"] = dados["plano_id"]
    if "modulos" in dados:
        modulos = [m for m in dados["modulos"] if m in MODULOS]
        if not modulos:
            raise ValueError("Escolha pelo menos um módulo.")
        limpo["modulos"] = modulos
    if "cidades" in dados:
        limpo["cidades"] = sorted({str(c).strip() for c in dados["cidades"] if str(c).strip()})
    if "validade" in dados:
        v = dados["validade"]
        limpo["validade"] = date.fromisoformat(v).isoformat() if v else None
    if "ativo" in dados:
        limpo["ativo"] = bool(dados["ativo"])
    if "usuarios" in dados:
        limpo["usuarios"] = max(1, int(dados["usuarios"]))
    if "segmento" in dados:
        if dados["segmento"] not in SEGMENTOS:
            raise ValueError(f"Segmento inválido: {dados['segmento']}")
        limpo["segmento"] = dados["segmento"]
    if "papel" in dados:
        if dados["papel"] not in PAPEIS:
            raise ValueError(f"Papel inválido: {dados['papel']}")
        limpo["papel"] = dados["papel"]
    return limpo


def atualizar_conta(uid: str, dados: dict, por: Optional[str] = None) -> dict:
    limpo = _validar(dados)
    limpo["atualizado_em"] = datetime.now(timezone.utc).isoformat()
    if por:
        limpo["atualizado_por"] = por
    ref = _db().collection("contas").document(uid)
    if not ref.get().exists:
        raise ValueError("Conta não encontrada (o usuário ainda não acessou o site).")
    ref.set(limpo, merge=True)
    return {"uid": uid, **ref.get().to_dict()}


def liberar_email(email: str, dados: dict, por: Optional[str] = None) -> tuple[str, dict]:
    """Aplica na conta se o e-mail já tem cadastro; senão grava convite."""
    email = email.strip().lower()
    uid = uid_por_email(email)
    db = _db()
    if uid and db.collection("contas").document(uid).get().exists:
        return "conta", atualizar_conta(uid, {**dados, "ativo": True}, por)
    limpo = {**_validar(dados), "ativo": True, "criado_em": datetime.now(timezone.utc).isoformat()}
    if por:
        limpo["criado_por"] = por
    db.collection("convites").document(email).set(limpo)
    return "convite", {"email": email, **limpo}


def listar_convites() -> list[dict]:
    return [{"email": d.id, **d.to_dict()} for d in _db().collection("convites").stream()]


def remover_convite(email: str) -> None:
    _db().collection("convites").document(email.strip().lower()).delete()


def situacao(conta: dict) -> str:
    """teste · ativo · vencendo · vencido · desativado (para o painel)."""
    if not conta.get("ativo", True):
        return "desativado"
    validade = _iso(conta.get("validade"))
    if validade and validade < _hoje().isoformat():
        return "vencido"
    if conta.get("plano_id") is None and conta.get("plano") == "Teste grátis":
        return "teste"
    if validade and validade <= (_hoje() + timedelta(days=7)).isoformat():
        return "vencendo"
    return "ativo"


def listar_usuarios(busca: str = "", segmento: str = "") -> list[dict]:
    """Contas do Firestore cruzadas com os cadastros (último acesso)."""
    try:
        logins = cadastros()
    except Exception:  # noqa: BLE001 — painel funciona mesmo sem a API de login
        logins = {}
    usuarios = []
    for doc in _db().collection("contas").stream():
        d = doc.to_dict()
        login = logins.get(doc.id, {})
        u = {
            "uid": doc.id,
            "email": d.get("email") or login.get("email"),
            "plano": d.get("plano"),
            "plano_id": d.get("plano_id"),
            "modulos": d.get("modulos", []),
            "cidades": d.get("cidades", []),
            "validade": _iso(d.get("validade")),
            "ativo": d.get("ativo", True),
            "papel": d.get("papel", "cliente"),
            "segmento": d.get("segmento"),
            "origem": d.get("origem"),
            "usuarios": d.get("usuarios", 1),
            "titular": d.get("titular"),
            "criado_em": d.get("criado_em") or login.get("criado_em"),
            "ultimo_acesso": login.get("ultimo_acesso"),
        }
        u["situacao"] = situacao({**d, "validade": u["validade"]})
        usuarios.append(u)
    emails = {u["uid"]: u["email"] for u in usuarios}
    for u in usuarios:  # membro de equipe: mostra o e-mail do titular
        u["titular_email"] = emails.get(u["titular"]) if u["titular"] else None
    if segmento == "sem":
        usuarios = [u for u in usuarios if not u["segmento"]]
    elif segmento:
        usuarios = [u for u in usuarios if u["segmento"] == segmento]
    termo = busca.strip().lower()
    if termo:
        usuarios = [u for u in usuarios if termo in (u["email"] or "").lower() or termo in (u["plano"] or "").lower()]
    return sorted(usuarios, key=lambda u: u.get("criado_em") or "", reverse=True)


def resumo() -> dict:
    usuarios = listar_usuarios()
    por_situacao: dict[str, int] = {}
    por_segmento: dict[str, int] = {}
    for u in usuarios:
        por_situacao[u["situacao"]] = por_situacao.get(u["situacao"], 0) + 1
        seg = u["segmento"] or "sem"
        por_segmento[seg] = por_segmento.get(seg, 0) + 1
    return {
        "usuarios": len(usuarios),
        "por_situacao": por_situacao,
        "por_segmento": por_segmento,
        "convites": len(listar_convites()),
    }
