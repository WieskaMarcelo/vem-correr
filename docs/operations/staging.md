# Staging: passo a passo (ADR-0009 e ADR-0010)

Tudo em planos gratuitos, sem cartão. Quem executa os logins e cola os segredos: Marcelo.
Nunca cole chaves, senhas ou a URL do banco em chat, issue ou commit.

## 1. Banco no Neon

1. Entre em neon.com (pode ser com o GitHub) e crie o projeto `vem-correr-staging`, PostgreSQL 16, região **AWS US East 1 (N. Virginia)**.
2. Em *Connect*, desligue *Connection pooling* e copie a URL **direta** (o host não tem `-pooler`).
3. Troque o começo `postgresql://` por `postgresql+psycopg://` e confira que termina com `sslmode=require`. Essa é a `DATABASE_URL`.

## 2. Segredo do proxy

Gere 64 caracteres aleatórios e guarde num gerenciador de senhas:
`python -c "import secrets; print(secrets.token_hex(32))"`. Esse é o `PROXY_SECRET`, usado no Render e no Cloudflare.

## 3. API no Render

1. Entre em render.com com o GitHub e dê acesso ao repositório `vem-correr`.
2. *New > Blueprint*, escolha o repositório: o Render lê o `render.yaml`.
3. Preencha os valores pedidos: `DATABASE_URL`, `PROXY_SECRET` e `APP_BASE_URL` (o endereço do site do passo 4, por exemplo `https://vem-correr-staging.pages.dev`; dá para ajustar depois).
4. O primeiro deploy roda as migrações e sobe a API. Se aparecer "ignora o RLS" no log, pare e me chame.
5. Teste: `https://<servico>.onrender.com/health` responde `{"status":"ok"}` e qualquer rota `/v1` responde 403.

## 4. Site no Cloudflare Pages

1. *Workers & Pages > Create > Pages*, conecte o repositório.
2. Build: diretório raiz `frontend`, comando `npm run build`, saída `dist`, variável `NODE_VERSION=22`.
3. Em *Settings > Variables and Secrets*: `API_ORIGIN=https://<servico>.onrender.com` e o mesmo `PROXY_SECRET` (como segredo).
4. Novo deploy e abra `https://<projeto>.pages.dev`. A primeira chamada pode levar 1 minuto (a API acorda).

## 5. Opcional: e-mail de verdade, ainda grátis

Sem isso, o cadastro não é confirmado no staging. No Resend (grátis), sem domínio, o remetente `onboarding@resend.dev` só entrega para o e-mail da sua própria conta:
no Render, `EMAIL_BACKEND=resend`, `EMAIL_FROM=Vem Correr <onboarding@resend.dev>` e `RESEND_API_KEY` (chave só de envio).

## Depois

Me avise quando cada parte estiver no ar para eu validar o fluxo no navegador. Staging recebe só dados de teste.
