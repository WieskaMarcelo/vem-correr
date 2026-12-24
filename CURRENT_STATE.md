# CURRENT_STATE

Última atualização: 2026-12-24.

## Fase atual

Fase 1 (Fundação), etapa 13: envio real de e-mail pelo Resend (ADR-0008).

## Pronto

- Especificação da Fase 0 aprovada e convertida para `docs/`.
- ADR-0001 a ADR-0008 aceitas.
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
- Auditoria de organização, convites, papéis e desligamentos (RF-15), gravada desde os PRs #19, #20 e #22, e tela de auditoria para o Owner com RLS na leitura (PR #24).

## Em andamento

- Envio real de e-mail pelo Resend (ADR-0008), em revisão por PR. Depois do merge, falta a conta e o domínio (ação do Marcelo).

## Ainda não iniciado

- Incluir o job do front-end no ruleset da `main` (ação do Marcelo).
- Teste ponta a ponta no navegador dentro do CI (hoje roda localmente).
- Textos dos Termos de Uso e da Política de Privacidade (hoje só há a versão "rascunho").
- Matriz completa do RF-10 com um teste por célula (CA-20) quando os módulos de pessoas e treinos existirem.
- RF-17 Entrar com Google (depois do e-mail real).
- RF-04, RF-05, RF-12 a RF-14 e RF-16 do módulo A. A auditoria de exportação, exclusão e administração entra com o RF-13, RF-14 e RF-16.
- Auditoria: registrar o alvo das ações (quem foi removido ou convidado) e paginação além dos 100 eventos mais recentes.
- ADR de hospedagem e provedor de nuvem (prevista na ADR-0001).
- Conta no Resend e domínio verificado (ação do Marcelo), para ligar o envio real em staging.
- Mencionar o Resend (dados nos EUA) na Política de Privacidade.

## Bloqueios e pendências

- Validar o problema com 3 a 5 treinadores antes da Fase 2.

## Último relatório

[`docs/reports/2026-12-24-fase-1-etapa-13.md`](docs/reports/2026-12-24-fase-1-etapa-13.md)
