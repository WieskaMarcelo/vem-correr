# ADR-0006: RLS na prática: papéis de banco e contexto do tenant

**Status:** Proposta (18/12/2026), aguardando aceite do Marcelo

**Contexto:** a ADR-0002 decidiu por tabelas compartilhadas com `organization_id` e RLS, e listou dois riscos que precisam virar testes: a aplicação não pode conectar com um usuário que ignora o RLS, e o contexto do tenant não pode vazar entre requisições no pool de conexões. Falta decidir como isso funciona na prática, antes da primeira tabela de organização (RF-06).

**Decisões:**

| Tema | Escolha | Alternativas | Por quê |
| --- | --- | --- | --- |
| Quem conecta | Dois papéis de banco: o dono (cria tabelas, roda migrações) e `vem_correr_app` (só lê e grava, sem `BYPASSRLS` e sem ser dono de nada). A API faz `SET ROLE vem_correr_app` em toda conexão nova e, ao iniciar, se recusa a subir se o papel efetivo for superusuário, tiver `BYPASSRLS` ou for dono de tabelas | Um usuário só, com `FORCE ROW LEVEL SECURITY` | Superusuário e dono da tabela ignoram RLS. Separar papéis segue o menor privilégio e impede que a API altere o esquema |
| Como o banco sabe o tenant | `SET LOCAL app.organization_id` e `app.user_id` no início de cada transação | `SET` comum; variável por conexão | `SET LOCAL` some sozinho no fim da transação, então o contexto nunca passa para a próxima requisição que usar a mesma conexão do pool |
| Sem contexto | As políticas comparam com `NULLIF(current_setting(..., true), '')::uuid`: sem contexto, a comparação é nula e nenhuma linha volta | Erro quando falta contexto | É exatamente o CA-14: um bug que esquece o contexto não vaza dados, só não encontra nada |
| Ver as próprias organizações | Política extra: a pessoa vê os próprios vínculos (`user_id` igual ao da sessão) e as organizações onde tem vínculo, mesmo sem organização ativa | Consulta fora do RLS com papel especial | Necessário para listar e trocar de organização (RF-07) sem abrir exceção de segurança |
| Criar organização | A aplicação gera o id, define o contexto com ele e insere a organização e o vínculo de Owner na mesma transação | Função `SECURITY DEFINER` no banco | Mantém a regra na aplicação, testável, e o RLS continua valendo |
| Organização ativa | Guardada na sessão do servidor (`sessions.active_organization_id`), validada contra os vínculos a cada requisição | Cabeçalho ou parâmetro enviado pelo navegador | Trocar de organização não exige novo login (RF-07), e o navegador não consegue forjar acesso: o vínculo é conferido sempre |

**Consequências:**

- O CI e os testes de repositório rodam com o papel `vem_correr_app`, para que permissões e RLS sejam realmente exercidos. A suíte `tests/integration/test_tenant_isolation.py` é obrigatória: confere o papel, o CA-14, que o contexto não vaza entre transações, que toda tabela com `organization_id` tem RLS (com lista explícita de exceções) e que a API não altera nem apaga a auditoria.
- Papéis valem para o servidor PostgreSQL inteiro. A migração 0006 cria `vem_correr_app` se não existir, e o downgrade só retira os privilégios.
- Em produção, `DATABASE_URL` aponta para um usuário de login sem privilégios, membro de `vem_correr_app` (o `SET ROLE` exige isso), e as migrações usam outra URL, com o dono. Em desenvolvimento, a mesma URL do dono funciona, porque o `SET ROLE` reduz os poderes da conexão da API. Isso entra no README e na ADR de hospedagem.
- Tabelas fora dos tenants (usuários, sessões, auditoria da plataforma) continuam sem RLS, como diz a ADR-0002.
