# Stage 1: build the frontend. Only its output reaches the final image, so it ships no Node or node_modules
FROM node:22-slim AS frontend
WORKDIR /build/frontend
# Dependencies first, so code changes don't reinstall them
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# vite.config.ts writes the build to ../static, i.e. /build/static
RUN npm run build

# Stage 2: the API, serving the built frontend at /
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

WORKDIR /srv

# Dependencies first, so code changes don't reinstall them
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY --from=frontend /build/static ./static

ENV PATH="/srv/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

RUN useradd --system --no-create-home appuser
USER appuser

# Cloud Run sets PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
