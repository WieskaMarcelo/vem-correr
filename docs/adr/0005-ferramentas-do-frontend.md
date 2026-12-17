# ADR-0005: Ferramentas do front-end

**Status:** Proposta (17/12/2026), aguardando aceite do Marcelo

**Contexto:** a ADR-0001 escolheu React com TypeScript para o front-end, mas deixou em aberto as ferramentas. A primeira entrega é um site com cadastro, confirmação de e-mail, login e área da conta (RF-01, RF-02), que precisa cumprir WCAG 2.1 AA (RNF-12), ter testes no CI e falar com a API usando o cookie de sessão HttpOnly (ADR-0003).

**Decisões e alternativas:**

| Tema | Escolha | Alternativas consideradas | Por quê |
| --- | --- | --- | --- |
| Tipo de aplicação | SPA (aplicação de página única) com Vite 8 | Next.js ou React Router em modo framework (renderização no servidor) | O produto fica atrás de login e não depende de SEO; a SPA não exige um segundo servidor Node e mantém o back-end Python como única fonte de regras |
| Rotas | React Router 8 em modo biblioteca | TanStack Router | Mais usado e documentado; o modo biblioteca permite migrar para o modo framework se um dia houver páginas públicas que precisem de SEO |
| Linguagem | TypeScript 6.0 em modo estrito | TypeScript 7 (compilador novo, em Go) | O typescript-eslint ainda só aceita TypeScript abaixo de 6.1; atualizar quando ele suportar o 7 |
| Lint | ESLint 9 + typescript-eslint (strict, com tipos) + jsx-a11y (strict) + react-hooks | ESLint 10; Biome | O jsx-a11y, que verifica acessibilidade no código, ainda não suporta ESLint 10; o Biome não tem regras de acessibilidade equivalentes |
| Formatação | Prettier | Biome | Padrão de mercado; zero configuração |
| Testes | Vitest + Testing Library + jsdom + axe-core | Jest; Cypress para tudo | Vitest usa a mesma configuração do Vite; a Testing Library testa pelo que a pessoa vê (rótulos, papéis), o que também força acessibilidade; axe-core audita WCAG em cada tela |
| Estado da sessão | Contexto React que pergunta ao servidor (GET /v1/identity/me) | Redux, Zustand, TanStack Query | Só há um estado global (quem está logado); uma biblioteca de estado seria peso sem uso por enquanto |
| Estilo | CSS próprio com variáveis | Tailwind, biblioteca de componentes | Poucas telas; CSS simples é mais fácil de entender e auditar; reavaliar quando houver um design system |
| Comunicação com a API | Mesma origem: em desenvolvimento o Vite repassa /v1 para a API | CORS com credenciais | Uma origem só dispensa CORS e mantém o cookie SameSite funcionando. Em produção, o mesmo domínio deve servir o site e a API (fica para a ADR de hospedagem) |

**Consequências:**

- O CI ganha um quarto job (front-end: formatação, lint, tipos, testes com cobertura mínima de 80%, build e `npm audit`). Para ele bloquear o merge, é preciso incluí-lo no ruleset da `main` (ação do Marcelo).
- O jsdom não calcula layout, então o contraste de cores não é verificado nos testes unitários. Ele é verificado com axe-core num navegador real (Chromium via Playwright) no teste ponta a ponta da etapa. Automatizar esse teste no CI fica como próxima melhoria.
- Os tipos da API são escritos à mão em `frontend/src/features/identity/api.ts` e validados em tempo de execução. Gerar os tipos a partir do OpenAPI (RNF-11) é a evolução natural quando a API crescer.
- Proteção contra CSRF hoje vem do cookie SameSite=Lax e de a API só aceitar JSON. Um token anti-CSRF entra antes de produção, junto com a ADR de hospedagem.
