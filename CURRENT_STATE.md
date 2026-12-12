# CURRENT_STATE

Última atualização: 2026-12-12.

## Fase atual

Fase 1 (Fundação), etapa 1: repositório, documentação versionada e pipeline de CI.

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0004 aceitas.
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).
- RF-01: domínio, casos de uso, senhas vazadas, persistência PostgreSQL (PRs #3 e #4).
- Proteção da `main` por ruleset (PR e CI obrigatórios).

## Em andamento

- RF-01 (cadastro): completo no backend, com rotas HTTP em revisão por PR. O e-mail é gravado em arquivo em desenvolvimento; o provedor real entra com a ADR de hospedagem.

## Ainda não iniciado

- Esqueleto do frontend (React com TypeScript).
- RF-02 a RF-16 do módulo A (próximo: RF-02, login e logout).
- Limite de requisições nas rotas públicas (RNF-03).
- ADR de hospedagem e provedor de nuvem (prevista na ADR-0001).
- Escolha do provedor de envio de e-mail.

## Bloqueios e pendências

- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-12-fase-1-etapa-4.md`](docs/reports/2026-12-12-fase-1-etapa-4.md)
