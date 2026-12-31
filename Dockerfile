FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY community.py factors.py main.py db.py predictions.py alembic.ini ./
COPY data data
COPY migrations migrations
COPY --from=ui /ui/dist web/dist
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
USER 10001
CMD ["sh","-c","alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port 8000 --no-proxy-headers"]
