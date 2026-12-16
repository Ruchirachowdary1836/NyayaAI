FROM python:3.11-slim

WORKDIR /workspace
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY packages ./packages
COPY apps/api ./apps/api
COPY apps/__init__.py ./apps/__init__.py
COPY pipelines ./pipelines

RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir . && mkdir -p data/processed

EXPOSE 10000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD sh -c "curl -fsS http://localhost:${PORT:-10000}/health || exit 1"
CMD ["sh", "-c", "exec uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers --forwarded-allow-ips='*'"]
