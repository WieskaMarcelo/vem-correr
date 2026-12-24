# ADR-0009: Hospedagem do staging

**Status:** Substituída em parte pela [ADR-0010](0010-staging-gratuito.md) (API no Render grátis, regiões nos EUA). O resto continua valendo. Aceita em 24/12/2026.

**Contexto:** a ADR-0001 previu uma ADR de hospedagem. O staging é uma cópia do sistema na internet, com dados de teste, para validar com treinadores antes de clientes reais (pendência da Fase 0). Ele precisa de três partes: o site em React, a API em Python e um PostgreSQL 16 que permita o papel sem privilégios da ADR-0006.

**Decisões:**

| Tema | Escolha | Por quê |
| --- | --- | --- |
| Site | Cloudflare Pages, construído a partir de `frontend/` | Grátis, o Marcelo já usa; entrega estática pela borda |
| API | Fly.io, região São Paulo (`gru`), imagem do `backend/Dockerfile` | Cerca de US$ 3 por mês; máquina para quando ninguém usa |
| Banco | Neon (PostgreSQL gerenciado), região São Paulo, plano grátis | 1 GB basta para staging; dados no Brasil |
| Mesma origem | Uma Pages Function repassa `/v1/*` do site para a API | O cookie de sessão continua da mesma origem, sem CORS e sem domínio próprio |
| IP real | A função envia o IP de quem chamou e um segredo compartilhado (`PROXY_SECRET`); a API recusa pedidos sem o segredo, exceto `/health` | Limite por IP (RNF-03) e auditoria (RF-15) precisam do IP real, e ninguém pode forjá-lo nem pular a borda |
| Migrações | `alembic upgrade head` como `release_command` do Fly | Rodam antes da nova versão entrar no ar; se falharem, o deploy para |
| Conexão com o banco | Endpoint direto do Neon, nunca o com pooler | O pooler do Neon trabalha por transação e perderia o `SET ROLE` feito na conexão (ADR-0006) |
| Papel da API | Migração 0009 dá ao dono do banco a participação no papel `vem_correr_app` | No PostgreSQL gerenciado o dono não é superusuário; sem isso a API não subiria |

**Consequências:**

- Ação do Marcelo: criar as contas (Cloudflare, Fly.io com cartão, Neon) e configurar os segredos. O passo a passo está em `docs/operations/staging.md`.
- O banco grátis do Neon dorme depois de 5 minutos parado e a máquina do Fly também para: o primeiro pedido depois de um tempo demora alguns segundos. Aceitável em staging, não em produção.
- A API conecta com o usuário dono do banco e assume o papel sem privilégios. Antes da produção, criar um usuário de login só para a API, sem ser dono das tabelas (menor privilégio).
- O deploy é manual (`fly deploy`) nesta etapa. Automatizar pelo GitHub Actions exige guardar um token do Fly como segredo do repositório, que é decisão do Marcelo.
- A imagem Docker não foi construída nesta sessão (sem Docker); a instalação equivalente foi testada localmente. O primeiro `fly deploy` é a prova final.
- O texto da Política de Privacidade precisa citar Cloudflare, Fly.io, Neon e Resend como operadores.
