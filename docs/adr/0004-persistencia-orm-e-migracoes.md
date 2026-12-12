# ADR-004: Persistência, ORM e migrações

**Status:** Aceita (12/12/2026)

**Contexto:** o RF-01 já tem domínio e casos de uso prontos, testados com repositórios em memória. Para persistir usuários é preciso escolher como o Python conversa com o PostgreSQL (ADR-0001) e como o esquema evolui. Há três restrições: o domínio não pode depender do ORM (Clean Architecture), o isolamento entre tenants usa Row-Level Security (ADR-0002), e os testes precisam rodar no CI.

**Alternativas:**

| Opção | A favor | Contra |
| --- | --- | --- |
| A. SQLAlchemy 2 com mapeamento imperativo + Alembic + psycopg 3 | Padrão de mercado em Python; o mapeamento imperativo liga tabelas às classes do domínio sem que elas importem nada do ORM; Alembic gera e versiona migrações | Curva de aprendizado do SQLAlchemy; mapeamento imperativo é menos comum nos tutoriais |
| B. SQLModel (Pydantic + SQLAlchemy) | Menos código, integra com FastAPI | As classes do domínio passam a herdar do ORM, o que quebra a regra de dependência; menos maduro |
| C. SQL puro com psycopg 3 + migrações em arquivos .sql | Controle total, ótimo para aprender SQL e RLS | Mapeamento manual de linhas para objetos; mais código repetitivo |

**Decisão:** opção A.

- Tabelas definidas em `infrastructure/`, mapeadas para as entidades do domínio sem alterá-las.
- Migrações com Alembic, revisadas no PR como código.
- Dois usuários de banco: um dono das tabelas, usado só pelas migrações, e outro da aplicação, sem privilégio de ignorar RLS (consequência da ADR-0002).
- Testes de repositório e de RLS rodam contra um PostgreSQL real, em container de serviço no CI. SQLite não serve, porque não tem RLS.

**Consequências:** testes de infraestrutura ficam mais lentos que os de domínio, por isso são separados. O CI ganha um serviço PostgreSQL. A versão do PostgreSQL será fixada na implementação.

**Decisões complementares (aceitas em 12/12/2026):**

1. **Validade do link de confirmação de e-mail:** 24 horas, com opção de reenviar.
2. **Fonte das senhas vazadas (RNF-01):** consulta à API Pwned Passwords do Have I Been Pwned, que usa anonimato-k (só os 5 primeiros caracteres do hash SHA-1 saem do servidor), em vez de uma lista local. Se o serviço estiver fora do ar, o cadastro segue (falha aberta) e o evento é registrado em log.

**Nota de implementação (2026-12-12, etapa 3 da Fase 1):** o repositório usa SQLAlchemy Core com conversão explícita entre linhas e entidades, e não o mapeamento imperativo do ORM. O mapeamento imperativo exigiria que as entidades fossem instrumentáveis (sem `slots`) e que os objetos de valor fossem mapeados como *composites*, o que levaria restrições do ORM para dentro do domínio. A decisão da ADR continua a mesma (SQLAlchemy 2 + Alembic + psycopg 3, domínio sem dependência do ORM); muda só a técnica de mapeamento. Cada módulo tem seu próprio schema no PostgreSQL (`identity`). O PostgreSQL fixado é o 16, igual no CI e no ambiente local.
