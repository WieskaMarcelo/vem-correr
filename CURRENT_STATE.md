# CURRENT_STATE

Última atualização: 2026-12-17.

## Fase atual

Fase 1 (Fundação), etapa 7: RF-03 (recuperação de senha) com telas.

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0004 aceitas.
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).
- RF-01 completo: domínio, persistência e rotas HTTP (PRs #3, #4 e #6).
- RF-02 completo: login e logout com sessão no servidor e bloqueio progressivo (PR #7). Falta a auditoria do CA-06 (RF-15).
- Proteção da `main` por ruleset (PR e CI obrigatórios).
- Site em React com TypeScript (PR #8, ADR-0005 aceita): início, cadastro, confirmação de e-mail, login e área da conta.

## Em andamento

- RF-03 recuperação de senha, backend e telas, em revisão por PR.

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
