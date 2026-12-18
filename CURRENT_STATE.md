# CURRENT_STATE

Última atualização: 2026-12-17.

## Fase atual

Fase 1 (Fundação), etapa 6: primeiro site navegável (front-end ligado ao RF-01 e ao RF-02).

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0004 aceitas.
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).
- RF-01 completo: domínio, persistência e rotas HTTP (PRs #3, #4 e #6).
- RF-02 completo: login e logout com sessão no servidor e bloqueio progressivo (PR #7). Falta a auditoria do CA-06 (RF-15).
- Proteção da `main` por ruleset (PR e CI obrigatórios).

## Em andamento

- Front-end React com TypeScript (etapa 6): início, cadastro, confirmação de e-mail, login e área da conta. ADR-0005 aceita em 2026-12-18.

## Ainda não iniciado

- Incluir o job do front-end no ruleset da `main` (ação do Marcelo, depois do merge da etapa 6).
- Teste ponta a ponta no navegador dentro do CI (hoje roda localmente).
- Textos dos Termos de Uso e da Política de Privacidade (hoje só há a versão "rascunho").
- RF-03 a RF-16 do módulo A.
- Limite por IP nas rotas públicas (parte restante do RNF-03).
- Auditoria (RF-15), necessária para completar o CA-06.
- ADR de hospedagem e provedor de nuvem (prevista na ADR-0001).
- Escolha do provedor de envio de e-mail (o e-mail é gravado em arquivo em desenvolvimento).

## Bloqueios e pendências

- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-17-fase-1-etapa-5.md`](docs/reports/2026-12-17-fase-1-etapa-5.md)
