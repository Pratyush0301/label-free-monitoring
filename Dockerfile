# Scoring service. Models are not in the image (they are derived from CC BY-NC-ND data):
# train them locally, then mount the folder.
#   docker build -t lfm .
#   docker run -p 8000:8000 -v "$PWD/models:/app/models" -v "$PWD/data/processed:/app/data/processed" lfm
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LFM_ROOT=/app \
    LFM_MODELS=base \
    LFM_DB=/app/data/processed/service.duckdb

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY config ./config

RUN useradd --create-home app && mkdir -p /app/models /app/data/processed && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "lfm.service:app_from_env", "--factory", "--host", "0.0.0.0", "--port", "8000"]
