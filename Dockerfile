# AstroGen — production Streamlit image
# Compatible with Hugging Face Spaces, Render, and local docker run.
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=8501

WORKDIR /app

# System libs for pyswisseph build, ReportLab/Pillow fonts & images
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        python3-dev \
        libfreetype6 \
        libfreetype6-dev \
        libjpeg62-turbo-dev \
        zlib1g-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Non-root user for safer container runs
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:${PORT}/_stcore/health" || exit 1

CMD ["bash", "-lc", "streamlit run app.py --server.port=${PORT} --server.address=0.0.0.0 --server.headless=true"]
