# Imagem da API para staging no Fly.io (ADR-0009).
# Duas etapas: a primeira instala as dependências travadas no uv.lock; a final leva só
# o ambiente pronto e o código, roda sem root e não contém segredos (RNF-06).

FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Dependências primeiro: a camada fica em cache enquanto o uv.lock não muda.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.13-slim
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY alembic.ini ./
COPY migrations ./migrations
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
# Sem --proxy-headers: o IP real chega pelo proxy confiável do Cloudflare (proxy.py).
CMD ["uvicorn", "vem_correr.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
