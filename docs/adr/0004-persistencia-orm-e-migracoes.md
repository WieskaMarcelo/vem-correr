# ADR-004: Persistência, ORM e migrações

**Status:** Proposta (2026-12-12), aguardando decisão do Marcelo

**Contexto:** o RF-01 já tem domínio e casos de uso prontos, testados com repositórios em memória. Para persistir usuários é preciso escolher como o Python conversa com o PostgreSQL (ADR-0001) e como o esquema evolui. Há três restrições: o domínio não pode depender do ORM (Clean Architecture), o isolamento entre tenants usa Row-Level Security (ADR-0002), e os testes precisam rodar no CI.

**Alternativas:**

| Opção | A favor | Contra |
| --- | --- | --- |
| A. SQLAlchemy 2 com mapeamento imperativo + Alembic + psycopg 3 | Padrão de mercado em Python; o mapeamento imperativo liga tabelas às classes do domínio sem que elas importem nada do ORM; Alembic gera e versiona migrações | Curva de aprendizado do SQLAlchemy; mapeamento imperativo é menos comum nos tutoriais |
| B. SQLModel (Pydantic + SQLAlchemy) | Menos código, integra com FastAPI | As classes do domínio passam a herdar do ORM, o que quebra a regra de dependência; menos maduro |
| C. SQL puro com psycopg 3 + migrações em arquivos .sql | Controle total, ótimo para aprender SQL e RLS | Mapeamento manual de linhas para objetos; mais código repetitivo |

**Decisão recomendada:** opção A.

- Tabelas definidas em `infrastructure/`, mapeadas para as entidades do domínio sem alterá-las.
- Migrações com Alembic, revisadas no PR como código.
- Dois usuários de banco: um dono das tabelas, usado só pelas migrações, e outro da aplicação, sem privilégio de ignorar RLS (consequência da ADR-0002).
- Testes de repositório e de RLS rodam contra um PostgreSQL real, em container de serviço no CI. SQLite não serve, porque não tem RLS.

**Consequências:** testes de infraestrutura ficam mais lentos que os de domínio, por isso são separados. O CI ganha um serviço PostgreSQL. A versão do PostgreSQL será fixada na implementação.

**Perguntas ligadas a esta etapa:**

1. **Validade do link de confirmação de e-mail:** o RF-01 não define. Recomendação: 24 horas, com opção de reenviar.
2. **Fonte das senhas vazadas (RNF-01):** consulta à API Pwned Passwords do Have I Been Pwned, que usa anonimato-k (só os 5 primeiros caracteres do hash SHA-1 saem do servidor), ou uma lista local. Recomendação: API, com falha aberta registrada em log se o serviço estiver fora do ar.
