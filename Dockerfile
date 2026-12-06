# syntax=docker/dockerfile:1

# ---------- base: зависимости ----------
FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# ---------- test: + dev-зависимости и тесты (docker compose --profile test run --rm tests) ----------
FROM base AS test
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt
COPY alembic.ini ./
COPY src ./src
COPY migrations ./migrations
COPY scripts ./scripts
COPY tests ./tests
CMD ["pytest", "-q"]

# ---------- runtime: итоговый образ сервиса (target по умолчанию) ----------
FROM base AS runtime
RUN useradd --create-home --uid 10001 appuser
COPY alembic.ini ./
COPY src ./src
COPY migrations ./migrations
COPY scripts ./scripts
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
  CMD python -c "import os,urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ.get(\"APP_PORT\",\"8000\")}/health', timeout=2)"
ENTRYPOINT ["/entrypoint.sh"]
