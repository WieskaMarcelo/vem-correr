# ADR-0006: Contexto de tenant e papel do banco para a RLS

**Status:** Proposta (18/12/2026)

**Contexto:** a ADR-0002 decidiu por tabelas compartilhadas com `organization_id` e RLS do PostgreSQL, e registrou dois riscos: (1) a aplicação não pode conectar como dona das tabelas ou superusuário, porque esses papéis ignoram a RLS; (2) o pool de conexões não pode carregar o tenant de uma requisição para outra. O RF-06 cria as primeiras tabelas de tenant (`organizations` e `memberships`), então esses dois pontos precisam de uma solução concreta agora.

**Decisões e alternativas:**

| Tema | Escolha | Alternativas consideradas | Por quê |
| --- | --- | --- | --- |
| Papel da aplicação | Papel `vem_correr_app` (NOLOGIN, sem SUPERUSER e sem BYPASSRLS), criado pela migração 0006. Cada conexão nova da aplicação executa `SET ROLE vem_correr_app` | Usuário de login separado, com URL própria, já agora | Funciona igual em desenvolvimento, no CI e em qualquer hospedagem, sem criar segredo novo. O usuário de login separado fica para a ADR de hospedagem (ver consequências) |
| Privilégios | SELECT, INSERT, UPDATE e DELETE nas tabelas do módulo; só INSERT em `audit_events` | Privilégio total no schema | Menor privilégio. A auditoria passa a ser só de inclusão também no banco, e não apenas por convenção do código (RF-15) |
| Contexto de tenant | `set_config('app.organization_id', ..., true)` e `set_config('app.user_id', ..., true)`, que valem só até o fim da transação | `SET` de sessão com limpeza ao devolver a conexão ao pool | O valor some sozinho no COMMIT ou ROLLBACK, então não há limpeza a esquecer. Há teste para isso |
| Sem contexto | Funções `identity.current_organization_id()` e `identity.current_user_id()` devolvem NULL, e nenhuma política aceita NULL | Erro quando o contexto falta | Atende ao CA-14 literalmente: nenhuma linha volta. Um erro também seria seguro, mas exigiria tratar exceção em toda leitura |
| Políticas | `tenant_isolation` (leitura e escrita só na organização ativa) em `organizations` e `memberships`, com `FORCE ROW LEVEL SECURITY`. Exceção só de leitura: a pessoa vê os próprios vínculos e as organizações em que tem vínculo | Só a política de tenant, com uma função `SECURITY DEFINER` para listar as organizações da pessoa | A pessoa precisa listar as organizações para escolher a ativa (RF-07). A exceção é estreita: só leitura e só dos próprios vínculos |
| `audit_events` | Fica sem RLS, com `organization_id` só como referência | RLS também na auditoria | A aplicação não lê a auditoria (só insere), então a RLS ali não protegeria nada. Quando o Owner puder ver a auditoria da organização, a leitura passa por política de tenant |

**Consequências:**

- Toda tabela nova com `organization_id` precisa de RLS forçada. Um teste de integração varre o banco e quebra o CI se alguma não tiver.
- Os testes de integração rodam como o papel da aplicação (`app_engine` e `app_connection`). Os fluxos ponta a ponta já existentes passaram a rodar assim e continuam verdes, o que prova que os privilégios bastam.
- **Risco aceito no desenvolvimento:** hoje a conexão entra como `postgres` (superusuário) e depois troca de papel. Uma injeção de SQL poderia executar `RESET ROLE` e voltar a ser superusuário. Antes de produção, a ADR de hospedagem deve criar um usuário de login sem privilégios, membro de `vem_correr_app`, e usar uma URL de banco diferente da das migrações.
- O papel vale para o cluster inteiro. O downgrade da migração revoga os privilégios, mas não apaga o papel, porque outro banco do mesmo servidor pode usá-lo.
- A camada de aplicação não sabe nada disso: quem define o contexto é o repositório, na infraestrutura. Os próximos repositórios de tenant (convites, atletas) recebem o tenant ativo da requisição (RF-07) e chamam `set_active_organization` antes de consultar.
