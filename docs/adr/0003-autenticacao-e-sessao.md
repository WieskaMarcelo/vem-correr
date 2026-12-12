# ADR-003: Autenticação e sessão

**Status:** Aceita (12/12/2026)

**Contexto:** RF-04 e RF-09 exigem que encerrar uma sessão ou remover um vínculo tenha efeito imediato. O cliente inicial é uma aplicação web; um app móvel pode vir depois.

**Decisão 1, quem autentica:**

| Opção | A favor | Contra |
| --- | --- | --- |
| A. Implementação própria com bibliotecas consolidadas (hash Argon2, tokens seguros) | Controle total; aprendizado profundo; sem custo por usuário | Responsabilidade de segurança nossa; mais testes e auditoria |
| B. Provedor gerenciado (Supabase Auth, Auth0, Clerk) | MFA, login social e recuperação prontos e testados | Custo cresce por usuário; o modelo de organizações e papéis ainda precisa ser nosso; acoplamento |
| C. Keycloak auto-hospedado | Completo, padrão aberto (OpenID Connect) | Pesado para operar sozinho; curva alta |

**Decisão 2, formato da sessão:**

| Opção | A favor | Contra |
| --- | --- | --- |
| A. Sessão no servidor, com ID opaco em cookie HttpOnly | Revogação imediata (atende RF-09 sem truques); simples e seguro para web | Consulta ao armazenamento de sessões a cada requisição |
| B. JWT de vida longa | Não precisa consultar nada | Não dá para revogar antes de expirar; se vazar, vale até o fim |
| C. JWT curto + refresh token | Funciona bem para app móvel | Mais peças móveis; revogação depende do refresh |

**Decisão:** implementação própria (1A) com sessão no servidor (2A), atrás de uma interface (porta, na linguagem da Clean Architecture). Assim, trocar por um provedor gerenciado no futuro muda só o adaptador, e não os casos de uso. A permissão é recalculada a cada requisição a partir do vínculo ativo, e não guardada na sessão, para que mudanças de papel valham na hora.

**Consequências:** a segurança do login passa a ser responsabilidade nossa. Mitigação: seguir o OWASP ASVS (nível 2) como checklist, cobrir os CA-01 a CA-06 com testes e fazer uma auditoria independente antes de produção. Quando houver app móvel, a opção 2C será avaliada em nova ADR.

> Esta é a decisão em que engenheiros seniores mais discordam. A recomendação comum no mercado é "não faça sua própria autenticação". Recomendo implementar aqui porque o objetivo do projeto inclui aprender, porque o escopo é pequeno (e-mail e senha, sem federação) e porque a interface permite voltar atrás. Se o produto for a produção com clientes pagantes antes da auditoria, a opção 1B passa a ser a mais prudente.
