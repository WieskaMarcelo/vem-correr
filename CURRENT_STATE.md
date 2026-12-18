# CURRENT_STATE

Última atualização: 2026-12-18.

## Fase atual

Fase 1 (Fundação), etapa 10: convites por e-mail (RF-08).

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0006 aceitas.
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).
- RF-01 completo: domínio, persistência e rotas HTTP (PRs #3, #4 e #6).
- RF-02 completo: login e logout com sessão no servidor e bloqueio progressivo (PR #7).
- Proteção da `main` por ruleset (PR e CI obrigatórios).
- Site em React com TypeScript (PR #8, ADR-0005 aceita): início, cadastro, confirmação de e-mail, login e área da conta.
- RF-03 recuperação de senha com telas (PR #15).
- Auditoria (RF-15) de login e recuperação de senha, e limite por IP (RNF-03), com os números aceitos (PR #17).
- RF-06 e RF-07: organizações com RLS e papel de banco sem privilégios, tela Minhas organizações (PR #19).

## Em andamento

- RF-08 convites por e-mail com telas (convidar, cancelar, aceitar pelo link), em revisão por PR.

## Ainda não iniciado

- Incluir o job do front-end no ruleset da `main` (ação do Marcelo).
- Teste ponta a ponta no navegador dentro do CI (hoje roda localmente).
- Textos dos Termos de Uso e da Política de Privacidade (hoje só há a versão "rascunho").
- RF-09 (desligamento e mudança de papel, inclui o CA-08), RF-10 (matriz de permissões).
- RF-04, RF-05, RF-12 a RF-14 e RF-16 do módulo A (RF-15 parcial: só os eventos que já existem).
- Auditoria dos eventos de organização, convites, papéis, exportação e exclusão (entram com o RF-06 em diante).
- ADR de hospedagem e provedor de nuvem (prevista na ADR-0001).
- Escolha do provedor de envio de e-mail (o e-mail é gravado em arquivo em desenvolvimento).

## Bloqueios e pendências

- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-18-fase-1-etapa-10.md`](docs/reports/2026-12-18-fase-1-etapa-10.md)
