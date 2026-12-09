FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    COOKIE_SECURE=1 \
    CODE_INTELLIGENCE_DATA_DIR=/data \
    CODE_INTELLIGENCE_MEMORY_DB=/data/memory.sqlite3

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY code_intelligence_mcp ./code_intelligence_mcp
COPY skills ./skills
RUN python -m pip install --no-cache-dir ".[cloud]" \
    && groupadd --system studio \
    && useradd --system --gid studio --home-dir /nonexistent --shell /usr/sbin/nologin studio \
    && mkdir -p /data \
    && chmod 700 /data && chown -R studio:studio /data

USER studio
EXPOSE 8080
CMD ["uvicorn", "code_intelligence_mcp.cloud:app", "--host", "0.0.0.0", "--port", "8080"]