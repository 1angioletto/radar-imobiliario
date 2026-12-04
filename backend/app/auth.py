"""Login (Firebase Auth / Identity Platform) e permissões por plano.

Fluxo de cada requisição de dados:
1. O site manda `Authorization: Bearer <ID token do Firebase>`.
2. `conta_atual` valida o token (assinatura do Google, emissor, audiência,
   validade) e carrega a conta em Firestore (`contas/{uid}`). No 1º acesso
   cria a conta com o plano de teste — ou com um convite pré-liberado.
3. `filtros_autorizados` recusa módulo fora do plano e restringe as cidades.

A checagem é no servidor: esconder botão no frontend não protege dado.
Com RADAR_AUTH_OBRIGATORIO=false (dev/testes), tudo é liberado.
"""
import logging
import threading
import time
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Optional

import requests
from fastapi import Depends, Header, HTTPException
from google.auth import jwt
from pydantic import BaseModel, Field

from .config import get_settings
from .deps import filtros_query
from .schemas import Filtros

logger = logging.getLogger(__name__)
_settings = get_settings()

MODULOS = ("venda", "aluguel")
PLANO_TESTE = {"plano": "Teste grátis", "modulos": ["venda"], "dias": 7}

_URL_CERTS = (
    "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
)
_certs: dict = {"valores": None, "expira": 0.0}
_lock_certs = threading.Lock()


class Conta(BaseModel):
    uid: str
    email: Optional[str] = None
    plano: str = PLANO_TESTE["plano"]
    modulos: list[str] = Field(default_factory=lambda: list(PLANO_TESTE["modulos"]))
    cidades: list[str] = Field(default_factory=list)  # vazio = todas
    validade: Optional[date] = None  # None = sem vencimento
    ativo: bool = True
    papel: str = "cliente"  # "admin" acessa o painel /admin

    @property
    def vencida(self) -> bool:
        return self.validade is not None and self.validade < date.today()


CONTA_LIVRE = Conta(uid="dev", email=None, plano="Desenvolvimento", modulos=list(MODULOS), papel="admin")


# ─── Token ───────────────────────────────────────────────────────────────────
def _certificados() -> dict:
    """Chaves públicas do Google para tokens do Firebase (cache pelo max-age)."""
    with _lock_certs:
        if _certs["valores"] is None or time.time() > _certs["expira"]:
            resp = requests.get(_URL_CERTS, timeout=10)
            resp.raise_for_status()
            idade = 3600
            for parte in resp.headers.get("Cache-Control", "").split(","):
                if parte.strip().startswith("max-age="):
                    idade = int(parte.strip().split("=")[1])
            _certs.update(valores=resp.json(), expira=time.time() + idade)
        return _certs["valores"]


def validar_token(token: str) -> dict:
    projeto = _settings.project_id
    try:
        claims = jwt.decode(token, certs=_certificados(), audience=projeto)
    except Exception as e:  # noqa: BLE001 — assinatura, expiração, audiência
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada. Entre de novo.") from e
    if claims.get("iss") != f"https://securetoken.google.com/{projeto}" or not claims.get("sub"):
        raise HTTPException(status_code=401, detail="Sessão inválida. Entre de novo.")
    return claims


# ─── Contas (Firestore) ──────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def _db():
    from google.cloud import firestore

    return firestore.Client(project=_settings.project_id)


def _para_conta(uid: str, dados: dict) -> Conta:
    validade = dados.get("validade")
    if isinstance(validade, datetime):
        validade = validade.date()
    elif isinstance(validade, str):
        validade = date.fromisoformat(validade)
    campos = set(Conta.model_fields)
    return Conta(uid=uid, **{k: v for k, v in {**dados, "validade": validade}.items() if k in campos})


def carregar_conta(uid: str, email: Optional[str]) -> Conta:
    """Lê a conta; no 1º acesso cria com convite (se houver) ou plano de teste."""
    db = _db()
    ref = db.collection("contas").document(uid)
    snap = ref.get()
    if snap.exists:
        return _para_conta(uid, snap.to_dict())

    convite = db.collection("convites").document(email.lower()).get() if email else None
    if convite is not None and convite.exists:
        dados = convite.to_dict()
        origem = "convite"
    else:
        dados = {
            "plano": PLANO_TESTE["plano"],
            "modulos": PLANO_TESTE["modulos"],
            "cidades": [],
            "validade": (date.today() + timedelta(days=PLANO_TESTE["dias"])).isoformat(),
        }
        origem = "teste"
    dados = {**dados, "email": email, "ativo": True, "criado_em": datetime.now(timezone.utc).isoformat()}
    ref.set(dados)
    logger.info("Conta criada (%s): %s", origem, email)
    return _para_conta(uid, dados)


# ─── Dependências FastAPI ────────────────────────────────────────────────────
def conta_atual(authorization: Optional[str] = Header(default=None)) -> Conta:
    if not _settings.auth_obrigatorio:
        return CONTA_LIVRE
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Entre para acessar os dados.")
    claims = validar_token(authorization.split(" ", 1)[1].strip())
    conta = carregar_conta(claims["sub"], claims.get("email"))
    if not conta.ativo:
        raise HTTPException(status_code=403, detail="Sua conta está desativada. Fale com o suporte.")
    return conta


def exigir_plano_valido(conta: Conta = Depends(conta_atual)) -> Conta:
    if conta.vencida:
        raise HTTPException(
            status_code=402,
            detail=f"Seu plano ({conta.plano}) venceu em {conta.validade:%d/%m/%Y}. Renove para continuar.",
        )
    return conta


def exigir_admin(conta: Conta = Depends(conta_atual)) -> Conta:
    if conta.papel != "admin":
        raise HTTPException(status_code=403, detail="Acesso restrito à administração.")
    return conta


def autorizar(filtros: Filtros, conta: Conta) -> Filtros:
    """Recusa módulo fora do plano e restringe às cidades liberadas."""
    if filtros.modulo not in conta.modulos:
        raise HTTPException(
            status_code=403,
            detail=f"Seu plano não inclui o módulo {filtros.modulo.capitalize()}.",
        )
    if conta.cidades:
        pedidas = [c for c in filtros.cidades if c in conta.cidades]
        filtros = filtros.model_copy(update={"cidades": pedidas or list(conta.cidades)})
    return filtros


def filtros_autorizados(
    filtros: Filtros = Depends(filtros_query), conta: Conta = Depends(exigir_plano_valido)
) -> Filtros:
    return autorizar(filtros, conta)
