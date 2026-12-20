"""Additive runtime helpers (config, deployment-facing utilities)."""

from runtime.openai_config import build_openai_client, resolve_openai_api_key

__all__ = ["build_openai_client", "resolve_openai_api_key"]
