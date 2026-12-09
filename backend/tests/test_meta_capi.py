"""API de Conversões da Meta: só com consentimento, dados em hash e sem travar o cadastro."""
import hashlib

import pytest
import requests
from fastapi.testclient import TestClient

from app import auth
from app.config import get_settings
from app.routers import conta as rota_conta
from app.services import meta_capi

ACEITO = {
    "consentimento": "aceito",
    "fbp": "fb.1.1765200000000.1234567890",
    "fbc": "fb.1.1765200000000.IwAR0abc-DEF_123",
    "url": "https://radar.example/alugar/boituva",
}


def _sha(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


def test_sem_consentimento_nao_monta_evento():
    assert meta_capi.montar_evento("u1", "a@b.com", {"consentimento": "recusado"}, "1.2.3.4", "UA") is None
    assert meta_capi.montar_evento("u1", "a@b.com", {}, "1.2.3.4", "UA") is None


def test_evento_usa_hash_e_mesmo_id_do_pixel():
    ev = meta_capi.montar_evento("u1", "  Fulano@Email.com ", ACEITO, "1.2.3.4", "UA")
    assert ev["event_name"] == "CompleteRegistration"
    assert ev["event_id"] == "cadastro-u1"  # igual ao eventID do Pixel: a Meta deduplica
    ud = ev["user_data"]
    assert ud["em"] == [_sha("fulano@email.com")] and ud["external_id"] == [_sha("u1")]
    assert ud["fbp"] == ACEITO["fbp"] and ud["fbc"] == ACEITO["fbc"]
    assert "Fulano" not in str(ev)  # nada de e-mail em texto
    assert ev["event_source_url"] == ACEITO["url"]


def test_cookies_invalidos_sao_ignorados():
    ev = meta_capi.montar_evento("u1", None, {**ACEITO, "fbp": "x", "fbc": "<script>", "url": "javascript:x"}, None, None)
    assert set(ev["user_data"]) == {"external_id"} and "event_source_url" not in ev


def test_sem_token_nao_envia(monkeypatch):
    monkeypatch.setattr(get_settings(), "meta_capi_token", "")
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("não devia chamar a Meta"))
    assert meta_capi.enviar_cadastro("u1", "a@b.com", ACEITO, None, None) is False


def test_envia_com_token_no_corpo_e_falha_nao_propaga(monkeypatch):
    monkeypatch.setattr(get_settings(), "meta_capi_token", "tok")
    chamadas = []

    class Resp:
        ok, status_code, text = True, 200, "{}"

    def post(url, json, timeout):
        chamadas.append((url, json))
        return Resp()

    monkeypatch.setattr(requests, "post", post)
    assert meta_capi.enviar_cadastro("u1", "a@b.com", ACEITO, "1.2.3.4", "UA") is True
    url, corpo = chamadas[0]
    assert "tok" not in url and corpo["access_token"] == "tok"
    assert url.endswith(f"/{get_settings().meta_pixel_id}/events")

    def falha(*a, **k):
        raise requests.ConnectionError("x")

    monkeypatch.setattr(requests, "post", falha)
    assert meta_capi.enviar_cadastro("u1", "a@b.com", ACEITO, None, None) is False


def test_rota_de_cadastro_agenda_envio(monkeypatch):
    from app.main import app

    monkeypatch.setattr(get_settings(), "auth_obrigatorio", True)
    monkeypatch.setattr(get_settings(), "warmup_habilitado", False)
    conta = auth.Conta(uid="u1", email="a@b.com", plano="Teste", modulos=[], cidades=[], validade=None)
    monkeypatch.setattr(auth, "validar_token", lambda t: {"sub": "u1", "email": "a@b.com"})
    monkeypatch.setattr(auth, "carregar_conta", lambda uid, email: conta)
    monkeypatch.setattr(rota_conta, "definir_segmento", lambda uid, s, o=None: conta)
    enviados = []
    monkeypatch.setattr(meta_capi, "enviar_cadastro", lambda *a: enviados.append(a))

    r = TestClient(app).post(
        "/api/conta/segmento",
        json={"segmento": "pessoa", "rastreio": ACEITO},
        headers={"Authorization": "Bearer x", "X-Forwarded-For": "9.8.7.6, 10.0.0.1", "User-Agent": "Teste"},
    )
    assert r.status_code == 200
    assert enviados == [("u1", "a@b.com", ACEITO, "9.8.7.6", "Teste")]
