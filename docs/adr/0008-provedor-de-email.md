# ADR-0008: Provedor de envio de e-mail

**Status:** Aceita (24/12/2026). Escolha do Marcelo entre Resend, Amazon SES e Postmark.

**Contexto:** confirmação de e-mail (RF-01), recuperação de senha (RF-03) e convites (RF-08) só funcionam para pessoas reais se o e-mail chegar. Até aqui, as mensagens eram gravadas em arquivo (`backend/.dev-outbox/`). O envio já passa pela porta `EmailSender`, então o provedor é um adaptador trocável. A hospedagem ainda não tem ADR.

**Opções avaliadas (preços conferidos em 24/12/2026):**

| Provedor | Grátis | Pago | Observações |
| --- | --- | --- | --- |
| Resend | 3.000 e-mails por mês, até 100 por dia | US$ 20 por mês (50 mil) | API HTTP simples; envio pela região São Paulo; dados da conta guardados nos EUA |
| Amazon SES | Créditos de novo cliente AWS | US$ 0,10 por mil | Mais barato em volume; exige conta AWS e sair do sandbox |
| Postmark | 100 por mês | US$ 15 por mês (10 mil) | Boa entrega; grátis pequeno demais para staging |

**Decisões:**

| Tema | Escolha | Por quê |
| --- | --- | --- |
| Provedor | Resend, pela API HTTP com `httpx` (já é dependência) | O plano grátis cobre staging e os primeiros clientes; não precisa de SDK nem de dependência nova |
| Configuração | `EMAIL_BACKEND=resend`, com `RESEND_API_KEY` e `EMAIL_FROM` no ambiente; `file` continua em desenvolvimento e testes | Segredo fora do código (RNF-06); a aplicação não sobe se faltar variável |
| Região de envio | São Paulo (sa-east-1), definida ao cadastrar o domínio no Resend | Menos latência para o público brasileiro |
| Falha no envio | Registra aviso no log e não derruba a requisição; uma nova tentativa em erro temporário, com a mesma `Idempotency-Key` | Na recuperação de senha, um erro só para quem tem conta revelaria a conta; a pessoa pode pedir o e-mail de novo |
| Log | Só o tipo da mensagem, o código de resposta e o id do Resend | Destinatário, link e token nunca vão para o log (RNF-05) |
| Formato | Texto simples, com os mesmos textos do arquivo de desenvolvimento | Menos superfície; HTML pode vir depois com identidade visual própria |

**Consequências:**

- Ação do Marcelo antes de staging: criar a conta no Resend, cadastrar e verificar um domínio próprio (registros SPF e DKIM no DNS) e gerar a chave da API com permissão só de envio.
- O Resend guarda metadados dos e-mails nos EUA. Isso é transferência internacional de dados pessoais (LGPD, art. 33) e precisa constar na Política de Privacidade.
- O envio acontece dentro da transação da requisição: se o Resend demorar, a requisição demora (até 5 segundos por tentativa). Uma fila de envio (padrão outbox) fica para quando o volume pedir.
- Falhas de envio só aparecem no log. Um alerta sobre `email_delivery_failed` entra com o monitoramento de staging.
- Trocar para o Amazon SES, se a hospedagem for na AWS, é escrever outro adaptador da mesma porta.
