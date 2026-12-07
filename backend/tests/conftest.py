"""Testes rodam sem login por padrão (dados locais/BigQuery mockados)."""
import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def _sem_login(monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_obrigatorio", False)
