# ADR-0010: Staging só com planos gratuitos

**Status:** Aceita (24/12/2026). Substitui em parte a ADR-0009 (hospedagem da API e regiões).

**Contexto:** em 24/12/2026 o Marcelo pediu para usar só planos gratuitos por enquanto. A ADR-0009 previa a API no Fly.io, que não tem plano grátis para contas novas (cerca de US$ 3 por mês).

**Decisões:**

| Tema | Antes (ADR-0009) | Agora | Por quê |
| --- | --- | --- | --- |
| API | Fly.io, São Paulo | Render, plano grátis, Virgínia (EUA), pelo `render.yaml` | Grátis, sem cartão; aceita a mesma imagem Docker |
| Banco | Neon grátis, São Paulo | Neon grátis, AWS us-east-1 (Virgínia) | Ficar perto da API: com a API nos EUA e o banco no Brasil, cada consulta cruzaria o continente |
| Migrações | `release_command` do Fly | Rodam ao iniciar o container, antes da API | O plano grátis do Render não tem comando de pré-deploy |
| E-mail | Resend com domínio próprio | `EMAIL_BACKEND=file` por padrão; opcional: Resend grátis sem domínio | Domínio custa dinheiro; sem domínio, o Resend só entrega para o e-mail do dono da conta |
| Site e proxy | Cloudflare Pages com Pages Function | Igual | Já era grátis |

Continuam valendo da ADR-0009: a mesma origem pelo proxy, o `PROXY_SECRET`, a conexão direta (sem pooler) com o Neon e a migração 0009.

**Limitações aceitas:**

- A API dorme depois de 15 minutos sem uso e leva cerca de 1 minuto para acordar. O banco também dorme depois de 5 minutos.
- Os dados de teste ficam nos EUA. Staging não pode receber dados reais (CLAUDE.md, regra 6).
- Sem e-mail real, ninguém confirma o cadastro: os e-mails ficam no disco do container, que é apagado ao reiniciar. Para testar o fluxo completo, ligar o Resend grátis sem domínio, que entrega só para o e-mail do Marcelo.
- 750 horas grátis por mês no Render e 100 horas de computação no Neon; acima disso o serviço é suspenso até o mês seguinte.
- O Render pode reiniciar o serviço grátis a qualquer momento.

**Consequências:**

- `backend/fly.toml` sai do repositório; entra `render.yaml` na raiz.
- Para produção, revisar esta ADR: região no Brasil, banco sem hibernação, e-mail com domínio próprio.
