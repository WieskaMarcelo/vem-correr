# CURRENT_STATE

Última atualização: 2026-12-12.

## Fase atual

Fase 1 (Fundação), etapa 1: repositório, documentação versionada e pipeline de CI.

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001, ADR-0002 e ADR-0003 aceitas.
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).

## Em andamento

- RF-01 (cadastro): domínio e casos de uso com TDD, em revisão por pull request. Falta persistência e rota HTTP.
- ADR-0004 (persistência, ORM e migrações): proposta, aguardando decisão.

## Ainda não iniciado

- Esqueleto do frontend (React com TypeScript).
- RF-02 a RF-16 do módulo A.
- ADR de hospedagem e provedor de nuvem (prevista na ADR-0001).

## Bloqueios e pendências

- Proteção da branch `main` (ruleset exigindo PR e CI verde) precisa ser ativada pelo Marcelo nas configurações do GitHub.
- Decidir a ADR-0004, a validade do link de confirmação e a fonte das senhas vazadas.
- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-12-fase-1-etapa-2.md`](docs/reports/2026-12-12-fase-1-etapa-2.md)
