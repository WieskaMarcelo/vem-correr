# ADR-001: Stack e estilo arquitetural

**Status:** Aceita (12/12/2026)

**Contexto:** o produto é um SaaS web, com equipe de uma pessoa em formação, interesse declarado em Python e IA, e exigência de Clean Architecture, SOLID, testes e banco relacional. O módulo de IA (fase futura) deve ser modular, com agentes, RAG e MCP.

**Alternativas:**

| Opção | A favor | Contra |
| --- | --- | --- |
| A. Python (FastAPI) + PostgreSQL + React com TypeScript | Python é a língua do ecossistema de IA; FastAPI gera OpenAPI automaticamente (RNF-11); tipagem com Pydantic; casa com seus estudos | Duas linguagens (Python e TypeScript); FastAPI é minimalista e exige montar a estrutura você mesmo |
| B. TypeScript de ponta a ponta (NestJS ou Next.js) + PostgreSQL | Uma linguagem só; NestJS já impõe módulos e injeção de dependência | Afasta do ecossistema Python de IA; Next.js mistura front e back, o que dificulta separar camadas |
| C. Java (Spring Boot) + PostgreSQL | Muito usado em empresas; segurança madura (Spring Security) | Curva de aprendizado e verbosidade maiores para uma equipe de uma pessoa |
| D. Supabase (BaaS) + front-end | Muito rápido para começar; você já conhece pela Saladeria Express | A lógica de negócio se espalha entre banco, políticas e front; ensina pouco de arquitetura de back-end; acoplamento ao fornecedor |

**Decisão:** opção A, organizada como **monólito modular** com Clean Architecture. Cada módulo da constituição (identity, athletes, training…) é uma pasta com camadas próprias: domínio (regras puras), aplicação (casos de uso), infraestrutura (banco, e-mail) e interface (HTTP). Módulos só conversam por interfaces públicas, nunca acessando tabelas uns dos outros. Versões exatas serão fixadas no início da Fase 1, consultando as versões estáveis da época.

**Por que não microsserviços:** eles resolvem problemas de equipes grandes e de escala que o projeto ainda não tem, e cobram em complexidade de deploy, rede e consistência. Um monólito bem modularizado pode ter módulos extraídos depois, quando houver motivo medido ("escalabilidade horizontal quando necessária", como diz a constituição).

**Consequências:** um único deploy e um único banco, simples de operar. Em troca, a disciplina de fronteiras entre módulos depende de convenção e de verificação automática (ex.: import-linter no CI). Hospedagem e provedor de nuvem ficam para uma ADR da Fase 1.
