# ADR-0007: Entrar com Google (RF-17)

**Status:** Proposta (18/12/2026), aguardando aceite do Marcelo. Implementação só depois do envio real de e-mail.

**Contexto:** a especificação da Fase 0 deixou o login social fora do MVP e apontou o Google como candidato forte para depois. Em 2026-12-18 o Marcelo pediu para trazer o "Entrar com Google" para a Fase 1. A ADR-0003 manda a autenticação ficar atrás de uma porta e a sessão no servidor; o login com Google precisa encaixar nisso sem abrir brecha de tomada de conta.

**Decisões:**

| Tema | Escolha | Alternativas | Por quê |
| --- | --- | --- | --- |
| Protocolo | OpenID Connect com o fluxo de código de autorização e PKCE, feito pelo backend | Fluxo implícito no navegador; botão do Google que entrega o token ao front-end | O token do Google nunca passa pelo JavaScript; o backend confere assinatura, emissor, público e `nonce` |
| Sessão | Depois do retorno do Google, o backend abre a mesma sessão do RF-02 (cookie HttpOnly) | Guardar o token do Google como sessão | Uma sessão só, com o mesmo logout, expiração e auditoria |
| Vínculo com conta existente | Só vincula automaticamente se o Google disser `email_verified=true` **e** a conta do Vem Correr já tiver o e-mail confirmado | Vincular sempre pelo e-mail; nunca vincular | Vincular sem as duas confirmações permite tomar a conta de outra pessoa (pre-account takeover) |
| Conta nova pelo Google | Criada já confirmada, mas a pessoa ainda aceita Termos e Política (RF-12) antes de usar | Pular o aceite | O consentimento da LGPD não vem do Google |
| Identificador | Guardar o `sub` do Google numa tabela de identidades externas ligada ao usuário | Usar o e-mail como chave | O e-mail pode mudar no Google; o `sub` não |
| Senha | Conta criada pelo Google pode definir senha depois pelo RF-03 | Exigir senha no cadastro | Menos atrito; o RF-03 já existe |

**Consequências:**

- Novo requisito RF-17 em `docs/requirements/identity.md`, com critérios de aceitação próprios.
- Exige cadastrar o app no Google Cloud (ação do Marcelo) e guardar o segredo do cliente fora do código (RNF-06).
- Login com Google entra na auditoria (RF-15) como os outros logins.
- A biblioteca de OIDC será escolhida na implementação, com a mesma análise de dependências do CI.
