FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /usr/local/bin/uv
WORKDIR /srv
ENV PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock ./
RUN UV_CONCURRENT_DOWNLOADS=2 uv sync --frozen --no-dev --no-cache && useradd --create-home shiftflow
COPY app app
COPY seeds seeds
COPY alembic alembic
COPY alembic.ini .
COPY docker/entrypoint.sh ./entrypoint.sh
USER shiftflow
CMD ["sh", "entrypoint.sh"]
