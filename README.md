# AstroGen

KP (Krishnamurti Paddhati) Vedic astrology — **static React + TypeScript web app** (always-on) with the original Python/Streamlit engine kept as reference & parity source.

The production UI is a Vite SPA that builds to `dist/` and deploys as static hosting (Grok Build / Netlify / any CDN). Chart math, KP tables, PDF/JSON export, and offline chat work with **zero API key**. Optional OpenAI chat uses a browser-stored key.

> Python Streamlit (`app.py`) remains in-repo for Swiss Ephemeris parity tests and legacy workflows.

---

## Quick start (static web — primary)

```bash
npm install
npm run test          # KP parity vs Python golden fixtures
npm run build         # → dist/
npm run preview       # http://127.0.0.1:4173
```

### Netlify

`netlify.toml` already sets `npm run build` → `publish = "dist"`.

### Grok Build / always-on static

Publish the repo root (Vite app). Preview with `npm run preview` before `publish-app`.

---

## Legacy Streamlit (optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
streamlit run app.py
```

### Python tests

```bash
pytest tests
```

---

## Production notes

| Concern | Approach |
|--------|----------|
| OpenAI key | Optional — sidebar / `st.secrets` / env; AI UI disabled when missing |
| Swiss Ephemeris | `pyswisseph` (imports as `swisseph`). Do **not** install the stub package named `swisseph` on PyPI |
| System packages | See `packages.txt` (build tools for pyswisseph + image libs) |
| Headless hosting | `.streamlit/config.toml` sets `headless=true`, binds `0.0.0.0` |

---

## Deploy

### Streamlit Community Cloud

1. Push this repo to GitHub.
2. [share.streamlit.io](https://share.streamlit.io) → **New app** → select repo, branch, `app.py`.
3. Optional: App settings → Secrets → `OPENAI_API_KEY = "sk-..."`.
4. Community Cloud installs `requirements.txt` and apt packages from `packages.txt`.

### Render (Blueprint)

```bash
# Connect the repo in Render, or:
# render.yaml is already present — create a Blueprint from it.
```

- Free web service starts with `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`
- Health check: `/_stcore/health`
- Set `OPENAI_API_KEY` in the Render dashboard if you want AI features

### Hugging Face Spaces

1. Create a **Docker** Space (or Python Space with `app.py` + `requirements.txt` + `packages.txt`).
2. For Docker Spaces, use the included `Dockerfile` (exposes 8501).
3. Add `OPENAI_API_KEY` as a Space secret when needed.

### Docker (any host)

```bash
docker build -t astrogen .
docker run --rm -p 8501:8501 -e OPENAI_API_KEY="${OPENAI_API_KEY:-}" astrogen
```

Health: `curl -fsS http://127.0.0.1:8501/_stcore/health`

---

## Architecture

See [AGENTS.md](AGENTS.md) for the frozen v1 calculation pipeline, scoring model, and location rules.

```
NATAL JSON → Prediction location (required) → Almanac / RP / Dasha evidence
           → PDF (Calculation & Evidence) + prediction_results / 90-day pack
           → AI interpreter (optional; narrative only)
```

---

## Secrets & privacy

- Never commit `.env`, `.streamlit/secrets.toml`, or real birth-data JSON.
- Fixtures in tests use a fictional subject only.
