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
PLANO_TESTE = {"plano": "Teste grátis", "dias": 7}

# Segmento escolhido no cadastro: define os módulos do teste grátis e separa
# público final de profissionais nas campanhas. Só o admin muda depois.
SEGMENTOS = {
    "pessoa": {"rotulo": "Procuro imóvel para morar", "teste": ["aluguel"]},
    "imobiliaria": {"rotulo": "Imobiliária", "teste": ["venda", "aluguel"]},
    "corretor": {"rotulo": "Corretor(a)", "teste": ["venda", "aluguel"]},
    "investidor": {"rotulo": "Investidor(a)", "teste": ["venda", "aluguel"]},
}

_URL_CERTS = (
    "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
)
_certs: dict = {"valores": None, "expira": 0.0}
_lock_certs = threading.Lock()


class Conta(BaseModel):
    uid: str
    email: Optional[str] = None
    plano: str = PLANO_TESTE["plano"]
    modulos: list[str] = Field(default_factory=list)  # teste grátis: liberados ao escolher o segmento
    cidades: list[str] = Field(default_factory=list)  # vazio = todas
    validade: Optional[date] = None  # None = sem vencimento
    ativo: bool = True
    papel: str = "cliente"  # "admin" acessa o painel /admin
    segmento: Optional[str] = None  # None = ainda não escolheu (o site pergunta)
    assinatura: Optional[dict] = None  # assinatura mensal no Asaas (services/pagamentos.py)
    usuarios: int = 1  # usuários do plano (titular + equipe)
    titular: Optional[str] = None  # uid do titular quando é membro de uma equipe

    @property
    def vencida(self) -> bool:
        return self.validade is not None and self.validade < date.today()


CONTA_LIVRE = Conta(
    uid="dev", email=None, plano="Desenvolvimento", modulos=list(MODULOS), papel="admin", segmento="imobiliaria"
)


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
            "modulos": [],  # liberados em definir_segmento
            "cidades": [],
            "validade": (date.today() + timedelta(days=PLANO_TESTE["dias"])).isoformat(),
        }
        origem = "teste"
    dados = {**dados, "email": email, "ativo": True, "criado_em": datetime.now(timezone.utc).isoformat()}
    ref.set(dados)
    logger.info("Conta criada (%s): %s", origem, email)
    return _para_conta(uid, dados)


CAMPOS_ORIGEM = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "pagina")


def limpar_origem(origem) -> dict | None:
    """Só as chaves conhecidas, como texto curto; o resto é descartado."""
    if not isinstance(origem, dict):
        return None
    limpo = {k: str(origem[k]).strip()[:100] for k in CAMPOS_ORIGEM if isinstance(origem.get(k), (str, int, float))}
    limpo = {k: v for k, v in limpo.items() if v}
    return limpo or None


def definir_segmento(uid: str, segmento: str, origem: dict | None = None) -> Conta:
    """1ª escolha do segmento. No teste grátis, libera os módulos do segmento.

    `origem` (utm_* do link de campanha) é gravada uma vez, junto com o cadastro.

    Não troca um segmento já escolhido (senão bastaria trocar para ganhar módulos);
    contas com plano pago ou convite mantêm os módulos do plano.
    """
    if segmento not in SEGMENTOS:
        raise HTTPException(status_code=422, detail="Segmento inválido.")
    ref = _db().collection("contas").document(uid)
    snap = ref.get()
    if not snap.exists:
        raise HTTPException(status_code=404, detail="Conta não encontrada.")
    dados = snap.to_dict()
    if dados.get("segmento"):
        raise HTTPException(status_code=409, detail="O perfil já foi escolhido. Fale com o suporte para mudar.")
    novo = {"segmento": segmento, "segmento_em": datetime.now(timezone.utc).isoformat()}
    origem = limpar_origem(origem)
    if origem and not dados.get("origem"):
        novo["origem"] = origem
    if dados.get("plano") == PLANO_TESTE["plano"] and not dados.get("plano_id"):
        atuais = dados.get("modulos") or []
        novo["modulos"] = [m for m in MODULOS if m in atuais or m in SEGMENTOS[segmento]["teste"]]
    ref.set(novo, merge=True)
    logger.info("Segmento %s: %s", segmento, dados.get("email"))
    return _para_conta(uid, {**dados, **novo})


# ─── Dependências FastAPI ────────────────────────────────────────────────────
def com_plano_do_titular(conta: Conta) -> Conta:
    """Membro de equipe usa o plano (módulos, cidades, validade) da conta titular."""
    if not conta.titular:
        return conta
    snap = _db().collection("contas").document(conta.titular).get()
    dados = snap.to_dict() if snap.exists else None
    if not dados or not dados.get("ativo", True):
        return conta.model_copy(update={"plano": "Equipe desativada", "modulos": [], "cidades": []})
    titular = _para_conta(conta.titular, dados)
    return conta.model_copy(update={
        "plano": f"Equipe · {titular.plano}", "modulos": titular.modulos, "cidades": titular.cidades,
        "validade": titular.validade, "usuarios": titular.usuarios,
    })


def conta_atual(authorization: Optional[str] = Header(default=None)) -> Conta:
    if not _settings.auth_obrigatorio:
        return CONTA_LIVRE
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Entre para acessar os dados.")
    claims = validar_token(authorization.split(" ", 1)[1].strip())
    conta = com_plano_do_titular(carregar_conta(claims["sub"], claims.get("email")))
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
