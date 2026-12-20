"""
Optional OpenAI configuration for AstroGen.

Chart math, KP tables, and PDF exports must work without a key.
AI readings / geocode fallback / org AI blocks degrade gracefully when unset.
"""
from __future__ import annotations

import os
from typing import Any


def _from_streamlit_secrets() -> str | None:
    try:
        import streamlit as st

        value = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        return None
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def resolve_openai_api_key(sidebar_value: str | None = None) -> str | None:
    """
    Resolve an OpenAI API key from (highest priority first):
    1. Sidebar / session override (user-provided for this session)
    2. Streamlit secrets (`OPENAI_API_KEY`)
    3. Environment variable `OPENAI_API_KEY`
    """
    for candidate in (
        (sidebar_value or "").strip(),
        _from_streamlit_secrets() or "",
        (os.getenv("OPENAI_API_KEY") or "").strip(),
    ):
        if candidate:
            return candidate
    return None


def build_openai_client(api_key: str | None = None) -> Any | None:
    """Return an OpenAI client when a key is available; otherwise None."""
    key = api_key if api_key is not None else resolve_openai_api_key()
    if not key:
        return None
    try:
        from openai import OpenAI

        return OpenAI(api_key=key)
    except Exception:
        return None
