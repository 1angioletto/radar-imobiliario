"""API de Conversões da Meta: avisa, pelo servidor, que uma conta foi criada.

Complementa o Meta Pixel, que no navegador interno do Facebook e com bloqueadores
costuma perder eventos. Regras:
- só envia se o visitante ACEITOU os cookies de medição (mesma base legal do Pixel);
- sem token configurado (RADAR_META_CAPI_TOKEN), não faz nada;
- o e-mail e o id da conta vão em hash SHA-256, nunca em texto;
- o `event_id` é o mesmo do Pixel (`cadastro-<uid>`), então a Meta não conta duas vezes;
- roda em segundo plano e qualquer falha só gera log: nunca atrapalha o cadastro.
"""
from __future__ import annotations

import hashlib
import logging
import re
import time

import requests

from ..config import get_settings

logger = logging.getLogger(__name__)

_FBC = re.compile(r"^fb\.\d\.\d{10,13}\.[\w-]{1,500}$")
_FBP = re.compile(r"^fb\.\d\.\d{10,13}\.\d{1,25}$")


def _hash(valor: str) -> str:
    return hashlib.sha256(valor.strip().lower().encode()).hexdigest()


def _texto(dados: dict, campo: str, limite: int) -> str | None:
    v = dados.get(campo)
    return v.strip()[:limite] if isinstance(v, str) and v.strip() else None


def montar_evento(uid: str, email: str | None, rastreio: dict, ip: str | None, user_agent: str | None) -> dict | None:
    """Evento CompleteRegistration no formato da API, ou None se não houver consentimento."""
    if not isinstance(rastreio, dict) or rastreio.get("consentimento") != "aceito":
        return None
    user_data: dict = {"external_id": [_hash(uid)]}
    if email:
        user_data["em"] = [_hash(email)]
    fbp, fbc = _texto(rastreio, "fbp", 120), _texto(rastreio, "fbc", 600)
    if fbp and _FBP.match(fbp):
        user_data["fbp"] = fbp
    if fbc and _FBC.match(fbc):
        user_data["fbc"] = fbc
    if ip:
        user_data["client_ip_address"] = ip[:64]
    if user_agent:
        user_data["client_user_agent"] = user_agent[:512]
    evento = {
        "event_name": "CompleteRegistration",
        "event_time": int(time.time()),
        "event_id": f"cadastro-{uid}",
        "action_source": "website",
        "user_data": user_data,
    }
    url = _texto(rastreio, "url", 500)
    if url and url.startswith("https://"):
        evento["event_source_url"] = url
    return evento


def enviar_cadastro(uid: str, email: str | None, rastreio: dict, ip: str | None, user_agent: str | None) -> bool:
    """Envia o cadastro à Meta. Devolve True se a Meta aceitou."""
    s = get_settings()
    if not s.meta_capi_token or not s.meta_pixel_id:
        return False
    evento = montar_evento(uid, email, rastreio, ip, user_agent)
    if not evento:
        return False
    corpo: dict = {"data": [evento], "access_token": s.meta_capi_token}  # no corpo, não na URL (não vai para logs)
    if s.meta_capi_test_code:
        corpo["test_event_code"] = s.meta_capi_test_code
    try:
        resp = requests.post(
            f"https://graph.facebook.com/{s.meta_api_versao}/{s.meta_pixel_id}/events",
            json=corpo,
            timeout=8,
        )
        if resp.ok:
            logger.info("API de Conversões: cadastro enviado (%s)", evento["event_id"])
            return True
        logger.warning("API de Conversões recusou (%s): %s", resp.status_code, resp.text[:300])
    except requests.RequestException as e:
        logger.warning("API de Conversões sem conexão: %s", type(e).__name__)
    return False
