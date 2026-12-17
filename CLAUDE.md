# CLAUDE.md

Regras permanentes para qualquer sessão do Claude neste repositório. Leia antes de modificar qualquer arquivo.

## Antes de começar

1. Leia `CURRENT_STATE.md` (onde o projeto está) e `ROADMAP.md` (fase atual e critérios).
2. Leia os requisitos do módulo em `docs/requirements/` e as ADRs em `docs/adr/` que afetam a tarefa.
3. Não avance de fase sem autorização explícita do Marcelo.

## Regras de execução (constituição do projeto)

1. Analisar a documentação antes de modificar código.
2. Não presumir requisitos inexistentes; se faltar requisito, perguntar.
3. Não implementar funcionalidades fora do escopo autorizado.
4. Não remover funcionalidades existentes sem autorização.
5. Não mascarar falhas de testes (nunca pular, desabilitar ou enfraquecer teste para passar).
6. Não utilizar dados de produção em testes.
7. Documentar decisões técnicas (ADR para decisões difíceis de reverter).
8. Executar validações após cada implementação.
9. Interromper a execução ao identificar riscos críticos.
10. Entregar relatório objetivo de cada etapa.

## Método

- SDD: nenhuma implementação sem RF, RNF e CA aprovados.
- TDD quando aplicável: domínio, autorização e isolamento começam pelo teste que falha.
- Clean Architecture e SOLID: o domínio não depende de framework, banco nem HTTP.
- Monólito modular (ADR-0001): cada módulo só expõe interfaces públicas; nenhum módulo acessa tabelas de outro.
- Multi-tenancy (ADR-0002): toda tabela com dados de organização tem `organization_id` e política RLS.
- Autenticação (ADR-0003): sessão no servidor; permissão recalculada a cada requisição.
- Todo commit e pull request referencia um RF, RNF, CA ou ADR (RNF-13).
- Referências de mercado (Treinus, Strava) servem só para funcionalidades; nunca copiar código, textos ou identidade visual.

## Comandos (backend)

Os testes de integração precisam de um PostgreSQL 16 local (`docker compose up -d db` na raiz
sobe um) e da variável `TEST_DATABASE_URL` (padrão:
`postgresql+psycopg://postgres@127.0.0.1:5432/vem_correr_test`).

```bash
cd backend
uv sync                      # instala dependências
uv run ruff check .          # lint
uv run ruff format --check . # formatação
uv run mypy                  # tipos
uv run lint-imports          # fronteiras de arquitetura
uv run pytest                # testes com cobertura
uv run alembic upgrade head  # aplica migrações (usa DATABASE_URL)
uv run uvicorn vem_correr.app:create_app --factory --reload  # API local (variáveis em .env.example)
```

Em desenvolvimento, os e-mails são gravados em `backend/.dev-outbox/` (nunca no log).

## Comandos (frontend)

Node 22. Com a API rodando na porta 8000, o Vite repassa `/v1` para ela (mesma origem, sem CORS).

```bash
cd frontend
npm ci                 # instala dependências travadas
npm run dev            # site em http://localhost:5173
npm run format:check   # formatação (Prettier)
npm run lint           # ESLint com regras de acessibilidade (jsx-a11y)
npm run typecheck      # TypeScript estrito
npm test               # Vitest + Testing Library + axe, cobertura mínima de 80%
npm run build          # build de produção
```

## Relatório obrigatório ao fim de cada etapa

Objetivo · trabalho realizado · arquivos · decisões · testes e evidências · problemas · riscos · critérios de aceitação · estado final · próxima etapa. Salvar em `docs/reports/AAAA-MM-DD-<assunto>.md` e atualizar `CURRENT_STATE.md`.

## Nunca

- Commitar segredos, `.env` ou dados pessoais reais.
- Fazer push direto em `main` depois do commit inicial: toda mudança entra por pull request com CI verde.
- Registrar em log senha, token, hash de senha, CPF ou dado de saúde (RNF-05).
