# CURRENT_STATE

Última atualização: 2026-12-24.

## Fase atual

Fase 1 (Fundação), etapa 15: staging só com planos gratuitos (ADR-0010).

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0010 aceitas (a 0009 substituída em parte pela 0010).
- Esqueleto do backend e pipeline de CI com quality gates (PR #1).
- RF-01 completo: domínio, persistência e rotas HTTP (PRs #3, #4 e #6).
- RF-02 completo: login e logout com sessão no servidor e bloqueio progressivo (PR #7).
- Proteção da `main` por ruleset (PR e CI obrigatórios).
- Site em React com TypeScript (PR #8, ADR-0005 aceita): início, cadastro, confirmação de e-mail, login e área da conta.
- RF-03 recuperação de senha com telas (PR #15).
- Auditoria (RF-15) de login e recuperação de senha, e limite por IP (RNF-03), com os números aceitos (PR #17).
- RF-06 e RF-07: organizações com RLS e papel de banco sem privilégios, tela Minhas organizações (PR #19).
- RF-08 convites por e-mail com telas (PR #20).
- RF-17 Entrar com Google registrado, ADR-0007 aceita (PR #21); implementação depois do e-mail real.
- RF-09 e RF-10: membros, mudança de papel, remoção e saída com tela (PR #22).
- Preparação do staging: Dockerfile, proxy do Cloudflare, migração 0009 (PR #26).
- Envio real de e-mail pelo Resend, ADR-0008 aceita (PR #25).
- Auditoria de organização, convites, papéis e desligamentos (RF-15), gravada desde os PRs #19, #20 e #22, e tela de auditoria para o Owner com RLS na leitura (PR #24).

## Em andamento

- Staging grátis: Render no lugar do Fly.io (ADR-0010), em revisão por PR. Depois, as contas e segredos (Marcelo, `docs/operations/staging.md`).

## Ainda não iniciado

- Incluir o job do front-end no ruleset da `main` (ação do Marcelo).
- Teste ponta a ponta no navegador dentro do CI (hoje roda localmente).
- Textos dos Termos de Uso e da Política de Privacidade (hoje só há a versão "rascunho").
- Matriz completa do RF-10 com um teste por célula (CA-20) quando os módulos de pessoas e treinos existirem.
- RF-17 Entrar com Google (depois do e-mail real).
- RF-04, RF-05, RF-12 a RF-14 e RF-16 do módulo A. A auditoria de exportação, exclusão e administração entra com o RF-13, RF-14 e RF-16.
- Auditoria: registrar o alvo das ações (quem foi removido ou convidado) e paginação além dos 100 eventos mais recentes.
- Usuário de login próprio da API no banco, sem ser dono das tabelas, antes da produção.
- E-mail com domínio próprio no Resend (adiado: só planos gratuitos por enquanto, ADR-0010).
- Citar Resend, Cloudflare, Render e Neon na Política de Privacidade (Resend guarda metadados nos EUA).

## Bloqueios e pendências

- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-24-fase-1-etapa-15.md`](docs/reports/2026-12-24-fase-1-etapa-15.md)
