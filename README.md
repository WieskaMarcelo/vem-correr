# Vem Correr

Plataforma SaaS para assessorias esportivas prescreverem treinos, acompanharem o desempenho dos atletas e manterem uma comunidade ativa.

Projeto em desenvolvimento orientado por especificação (SDD). Comece por:

- [`ROADMAP.md`](ROADMAP.md): fases e status.
- [`CURRENT_STATE.md`](CURRENT_STATE.md): onde o projeto está agora.
- [`docs/`](docs/): visão, requisitos, ADRs e relatórios.
- [`CLAUDE.md`](CLAUDE.md): regras de trabalho para o Claude (valem também para pessoas).

## Rodar localmente

1. Banco: `docker compose up -d db` (PostgreSQL 16) e crie o banco de desenvolvimento com `docker compose exec db createdb -U postgres vem_correr`.
2. Variáveis: copie `.env.example` (na raiz) para `.env` e carregue no terminal com `set -a; source .env; set +a`. A API lê só variáveis de ambiente, não o arquivo.
3. API: em `backend/`, rode `uv sync`, `uv run alembic upgrade head` e `uv run uvicorn vem_correr.app:create_app --factory --reload`.
4. Site: em `frontend/`, rode `npm ci` e `npm run dev`, e abra http://localhost:5173.
5. O e-mail de confirmação não é enviado de verdade em desenvolvimento: o link fica num arquivo em `backend/.dev-outbox/`.

Repositório privado. Todos os direitos reservados.
