"""
Production smoke paths: chart → pack → PDF without OpenAI or Streamlit UI.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_requirements_pin_pyswisseph_not_stub():
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "pyswisseph" in text
    # Guard against the empty PyPI stub named `swisseph`
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        name = stripped.split("==")[0].split(">=")[0].split("<")[0].strip().lower()
        assert name != "swisseph", "requirements must not pin the stub package `swisseph`"


def test_deploy_artifacts_exist():
    for rel in (
        "Dockerfile",
        "render.yaml",
        "packages.txt",
        ".streamlit/config.toml",
        "README.md",
        "runtime/openai_config.py",
    ):
        assert (ROOT / rel).is_file(), rel


def test_swisseph_importable():
    import swisseph as swe

    swe.set_sid_mode(swe.SIDM_LAHIRI)
    assert swe.julday(1992, 3, 15, 5.0) > 0


def test_natal_chart_smoke(natal):
    assert natal["planets"]["Sun"]["sign"]
    assert natal["cuspal_sublords"]["1"]
    assert natal["dasha"]["locked_periods"] or natal["dasha"].get("maha")


def test_pack_builder_smoke(natal):
    from analysis.pack_builder import SCHEMA_VERSION, build_90day_pack

    pack = build_90day_pack(
        natal,
        start_date=date(2026, 11, 1),
        num_days=3,
        prediction_city="Hyderabad, India",
        prediction_lat=17.385,
        prediction_lng=78.4867,
        prediction_tz="Asia/Kolkata",
        reference_time="09:00",
    )
    assert pack.get("schema_version") == SCHEMA_VERSION
    assert isinstance(pack.get("days"), list)
    assert len(pack["days"]) == 3


def test_unified_pdf_smoke(natal):
    from analysis.context import build_prediction_context
    from reports.unified_pdf import build_unified_pdf
    from schemas.event_houses import ALL_TOPICS

    loc = dict(
        query_location="Hyderabad, India",
        query_lat=17.385,
        query_lng=78.4867,
        query_tz="Asia/Kolkata",
    )
    ctx = build_prediction_context(
        natal,
        date(2026, 11, 22),
        "09:00:00",
        query_mode="LONG_TERM",
        topics=list(ALL_TOPICS),
        **loc,
    )
    buf = build_unified_pdf(
        natal,
        ctx,
        chart_result=None,
        almanac_days=1,
        topics=list(ALL_TOPICS),
        include_almanac=False,
        query_lat=loc["query_lat"],
        query_lng=loc["query_lng"],
        query_tz=loc["query_tz"],
    )
    assert buf.getvalue().startswith(b"%PDF")


def test_app_py_does_not_hard_stop_without_openai():
    """Regression: missing OPENAI_API_KEY must not call st.stop() at startup."""
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "Missing API key" not in src
    assert "resolve_openai_api_key" in src
    assert "AI_ENABLED" in src
