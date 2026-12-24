# Staging: passo a passo (ADR-0009)

Quem executa: Marcelo (contas e segredos são pessoais). Tempo estimado: 1 hora.
Nunca cole chaves, senhas ou a URL do banco em chat, issue ou commit.

## 1. Banco no Neon

1. Crie a conta em neon.com e um projeto `vem-correr-staging` na região **São Paulo (AWS sa-east-1)**, com PostgreSQL 16.
2. Em *Connection details*, desligue *Connection pooling* e copie a URL **direta** (o host não tem `-pooler`).
3. Troque o começo `postgresql://` por `postgresql+psycopg://` e confira que termina com `?sslmode=require`. Essa é a `DATABASE_URL`.

## 2. API no Fly.io

1. Crie a conta em fly.io (pede cartão) e instale o `flyctl`.
2. Na pasta `backend/`: `fly launch --no-deploy --copy-config` e escolha um nome livre para o app (atualize `app` no `fly.toml` se mudar).
3. Gere o segredo do proxy (64 caracteres): `python -c "import secrets; print(secrets.token_hex(32))"`. Guarde num gerenciador de senhas.
4. Configure os segredos:
   ```bash
   fly secrets set DATABASE_URL='...' PROXY_SECRET='...' EMAIL_BACKEND=resend RESEND_API_KEY='...'
   fly secrets set APP_BASE_URL='https://<seu-projeto>.pages.dev' EMAIL_FROM='Vem Correr <nao-responda@seu-dominio>'
   ```
   Sem o Resend pronto, use `EMAIL_BACKEND=file` e deixe de fora `RESEND_API_KEY` e `EMAIL_FROM` por enquanto (os e-mails ficam no disco da máquina e somem ao reiniciar).
5. `fly deploy`. As migrações rodam antes; se a API não subir com a mensagem "ignora o RLS", pare e me chame.
6. Teste: `curl https://<app>.fly.dev/health` responde `{"status":"ok"}`, e qualquer rota `/v1` responde 403 (só o site entra).

## 3. Site no Cloudflare Pages

1. Em *Workers & Pages > Create > Pages*, conecte o repositório `vem-correr`.
2. Configuração do build: diretório raiz `frontend`, comando `npm run build`, saída `dist`, variável `NODE_VERSION=22`.
3. Em *Settings > Variables and Secrets* (produção e preview): `API_ORIGIN=https://<app>.fly.dev` e o mesmo `PROXY_SECRET` (marcado como segredo).
4. Faça um novo deploy e abra `https://<seu-projeto>.pages.dev`: cadastro, confirmação, login e organizações devem funcionar.

## 4. Resend

1. Crie a conta, adicione o domínio na região **São Paulo** e copie os registros SPF e DKIM para o DNS do domínio.
2. Gere uma chave com permissão só de envio e coloque em `RESEND_API_KEY` (passo 2.4).

## Depois

- Me avise quando cada parte estiver no ar para eu validar o fluxo completo no navegador.
- Dados de staging são só de teste: nada de dados reais de atletas (CLAUDE.md, regra 6).
