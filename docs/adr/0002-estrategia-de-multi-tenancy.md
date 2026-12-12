# ADR-002: Estratégia de multi-tenancy

**Status:** Aceita (12/12/2026)

**Contexto:** RF-11 e RNF-04 exigem isolamento forte entre organizações. A expectativa inicial é de dezenas a poucas centenas de organizações pequenas.

**Alternativas:**

| Opção | Isolamento | Custo e operação | Quando faz sentido |
| --- | --- | --- | --- |
| A. Banco compartilhado, tabelas compartilhadas, coluna tenant\_id + Row-Level Security (RLS) do PostgreSQL | Bom, com duas camadas (aplicação e banco) | Baixo: uma migração serve a todos | Muitos tenants pequenos, que é o nosso caso |
| B. Um schema por tenant | Maior | Médio: migrações rodam N vezes; complica relatórios entre tenants | Dezenas de tenants médios com exigências de isolamento |
| C. Um banco por tenant | Máximo | Alto: custo e operação multiplicados | Clientes grandes com exigência contratual |

**Decisão:** opção A. Toda tabela com dados de organização tem `organization_id` obrigatório. A aplicação filtra por ele, e o banco aplica políticas RLS que leem o tenant da sessão da conexão. Se o contexto não for definido, o banco não devolve nada (CA-14). Usuários ficam fora do tenant; os vínculos (memberships) ficam dentro.

**Consequências:** isolamento em duas camadas com custo baixo. Riscos: a aplicação não pode conectar ao banco com um usuário dono das tabelas (que ignora RLS), e o pool de conexões precisa limpar o contexto entre requisições. Os dois riscos viram testes obrigatórios. Migrar um cliente grande para a opção C no futuro continua possível, porque todo dado já carrega o seu tenant.
