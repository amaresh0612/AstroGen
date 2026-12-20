"""Optional OpenAI key resolution — must never require a key at import time."""
from __future__ import annotations

import os

from runtime.openai_config import build_openai_client, resolve_openai_api_key


def test_resolve_prefers_sidebar_override(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert resolve_openai_api_key(" sk-test-sidebar ") == "sk-test-sidebar"


def test_resolve_falls_back_to_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-env")
    assert resolve_openai_api_key("") == "sk-from-env"
    assert resolve_openai_api_key(None) == "sk-from-env"


def test_resolve_none_when_unset(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert resolve_openai_api_key("") is None
    assert resolve_openai_api_key(None) is None


def test_build_client_none_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert build_openai_client(None) is None
    assert build_openai_client("") is None


def test_build_client_with_explicit_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = build_openai_client("sk-test-explicit")
    assert client is not None
