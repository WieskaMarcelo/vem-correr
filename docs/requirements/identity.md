# Módulo A: Identidade e autenticação

> Fonte: especificação da Fase 0, aprovada por Marcelo em 2026-12-12. Mudanças passam por pull request.

## Módulo A, Identidade e autenticação: requisitos funcionais

O módulo A responde a três perguntas em toda requisição: quem é você (autenticação), em nome de qual organização está agindo (tenant) e o que pode fazer nela (autorização). Todos os outros módulos dependem dessas respostas, por isso ele vem primeiro.

### Modelo conceitual

- **Usuário**: a pessoa, com e-mail único na plataforma. Não pertence a nenhum tenant.
- **Organização**: o tenant (assessoria, academia, clube).
- **Vínculo (membership)**: liga um usuário a uma organização com um papel. É aqui que o tenant e o RBAC se encontram.
- **Papel**: Owner, Coach ou Athlete. Um papel Admin fica fora do MVP.

### Autenticação e conta

- **RF-01 Cadastro**: a pessoa cria conta com nome, e-mail e senha, e aceita os Termos de Uso e a Política de Privacidade vigentes. A conta só é ativada após confirmar o e-mail por link.
- **RF-02 Login e logout**: login com e-mail e senha; logout encerra a sessão no servidor, e não apenas no navegador.
- **RF-03 Recuperação de senha**: envio de link de uso único com validade curta. A resposta da tela é a mesma exista ou não o e-mail, para não revelar quem tem conta. *Detalhado em 2026-12-18 (aceito pelo Marcelo):* o link vale 1 hora e um novo pedido cancela o anterior; trocar a senha encerra todas as sessões; se o e-mail ainda estava pendente, a troca o confirma; depois da troca a pessoa entra de novo.
- **RF-04 Sessões ativas**: o usuário vê seus dispositivos conectados e pode encerrar qualquer sessão. Trocar a senha encerra todas as outras.
- **RF-17 Entrar com Google** *(incluído na Fase 1 em 2026-12-18, a pedido do Marcelo; ADR-0007 aceita)*: a pessoa entra ou cria a conta com o Google. Uma conta existente só é vinculada se o Google confirmar o e-mail e a conta do Vem Correr já estiver confirmada. Conta nova aceita Termos e Política antes de usar. Implementação depois do envio real de e-mail.
- **RF-05 MFA**: segundo fator por aplicativo autenticador (TOTP), opcional para todos na Fase 1 e obrigatório para o papel Owner antes do primeiro cliente real.

### Organizações e vínculos

- **RF-06 Criar organização**: um usuário cria uma organização e passa a ser seu Owner. Toda organização tem sempre pelo menos um Owner.
- **RF-07 Várias organizações**: um usuário pode ter vínculos com várias organizações e escolhe qual está ativa. Trocar de organização não exige novo login.
- **RF-08 Convite**: Owner (e Coach, para atletas) convida por e-mail, definindo o papel. O convite expira em 7 dias, é de uso único e pode ser cancelado. *Detalhado em 2026-12-18 (aceito pelo Marcelo):* o convite fica preso ao e-mail convidado e só é aceito por quem entrou com essa conta (quem não tem conta se cadastra e volta ao link); convidar de novo o mesmo e-mail na mesma organização cancela o link anterior; quem já é membro não é convidado; o Owner cancela qualquer convite e o Coach só os de atleta; ao aceitar, a organização passa a ser a ativa; criar, aceitar e cancelar ficam na auditoria.
- **RF-09 Desligamento**: Owner remove um vínculo ou muda o papel de alguém. O acesso é perdido na próxima requisição, sem esperar a sessão expirar. Os dados criados pela pessoa continuam na organização. *Implementado em 2026-12-18:* pela negação por padrão do RF-10, só o Owner remove ou muda papéis (inclusive de atletas); quem sai da organização ativa deixa de tê-la em uso; remover e sair pedem confirmação na tela.

### Autorização (RBAC) e isolamento

- **RF-10 Matriz de permissões**: as ações permitidas a cada papel seguem a tabela abaixo. Qualquer ação não listada é negada (negação por padrão).
- **RF-11 Isolamento entre tenants**: toda leitura e escrita de dados de organização é restrita à organização ativa. Tentar acessar um recurso de outra organização retorna "não encontrado", e não "proibido", para não confirmar que o recurso existe.

| Permissão | Owner | Coach | Athlete |
| --- | --- | --- | --- |
| Editar dados e configurações da organização | Sim | Não | Não |
| Convidar e remover treinadores | Sim | Não | Não |
| Convidar atletas | Sim | Sim | Não |
| Ver lista de membros | Sim | Sim (atletas) | Não |
| Ver log de auditoria da organização | Sim | Não | Não |
| Ver e editar o próprio perfil | Sim | Sim | Sim |
| Sair da organização | Sim, se houver outro Owner | Sim | Sim |

### LGPD e auditoria

- **RF-12 Registro de consentimento**: cada aceite de Termos e Política guarda a versão do documento, data e hora. Uma nova versão exige novo aceite no próximo login. O mecanismo já suporta consentimentos específicos, como dados de saúde, que serão coletados na Fase 2.
- **RF-13 Portabilidade e acesso**: o titular baixa todos os seus dados pessoais em formato legível por máquina (JSON).
- **RF-14 Exclusão de conta**: o titular solicita a exclusão. Os dados pessoais são apagados ou anonimizados em até 15 dias, exceto o que a lei obriga a guardar, como logs de acesso por 6 meses (Marco Civil da Internet, art. 15).
- **RF-15 Auditoria**: ficam registrados login com sucesso e falha, troca e recuperação de senha, convites, mudanças de papel, desligamentos, exportação e exclusão de dados, e ações de administração da plataforma. Cada registro tem quem, o quê, quando, organização e origem (IP). *Detalhado em 2026-12-24:* o Owner vê o log da organização em uso (os 100 eventos mais recentes) com quem, o quê e quando; o IP continua gravado, mas não aparece na tela, por minimização de dados. O banco só devolve eventos da organização do contexto (RLS). Eventos sem organização, como login, não aparecem para ninguém pela API. Nada é apagado: a API não tem permissão de UPDATE nem DELETE, o que cobre a guarda mínima de 6 meses do RF-14.
- **RF-16 Administração mínima da plataforma**: um administrador da plataforma cria e suspende organizações. Uma organização suspensa não permite login no seu contexto. Toda ação de administração é auditada.

### Fora do escopo do módulo A nesta fase

Login social com Apple e outros provedores, SSO corporativo, papéis personalizáveis pelo cliente e login por celular. O login com Google saiu desta lista em 2026-12-18 e virou o RF-17.

### Por que isso importa

Repare na diferença entre RF-11 e RF-10. O RBAC diz o que um Coach pode fazer; o isolamento diz em qual organização. Um bug comum em SaaS é checar só o papel: o Coach da assessoria X consegue abrir o atleta da assessoria Y porque "Coach pode ver atletas". Esse tipo de falha tem nome no OWASP API Top 10: BOLA (Broken Object Level Authorization), e é o primeiro da lista.

## Requisitos não funcionais do módulo A

Os requisitos não funcionais dizem como o sistema deve se comportar, e não o que ele faz. Cada um tem uma meta mensurável, porque um RNF que não pode ser medido não pode ser aprovado num quality gate.

| ID | Categoria | Requisito | Como verificar |
| --- | --- | --- | --- |
| RNF-01 | Segurança | Senhas guardadas apenas como hash Argon2id (ou bcrypt com custo mínimo 12). Política mínima de 10 caracteres e bloqueio de senhas vazadas conhecidas | Teste automatizado inspeciona o banco; revisão de código |
| RNF-02 | Segurança | Sessão em cookie HttpOnly, Secure e SameSite; expira após 30 dias de inatividade. Token de convite, verificação e recuperação com no mínimo 128 bits aleatórios, guardado como hash | Testes de integração; inspeção dos cabeçalhos |
| RNF-03 | Proteção contra abuso | Limite de tentativas de login: 5 falhas por conta em 15 minutos geram atraso progressivo; limite por IP nas rotas públicas (aceito em 2026-12-18: 10 pedidos de e-mail e 30 logins por IP a cada 15 minutos) | Teste automatizado de força bruta |
| RNF-04 | Isolamento | Isolamento entre tenants garantido em duas camadas: na aplicação e no banco (ver ADR-002). Uma falha na aplicação não pode, sozinha, vazar dados | Suíte de testes de isolamento obrigatória no CI |
| RNF-05 | Privacidade | Logs de aplicação nunca contêm senha, token, CPF ou dado de saúde. Coleta mínima: o módulo A pede só nome e e-mail | Teste que varre logs gerados nos testes; checklist de revisão |
| RNF-06 | Segurança | Comunicação só por HTTPS (TLS 1.2 ou superior); segredos fora do código, em variáveis de ambiente ou cofre | Varredura de segredos no CI (ex.: gitleaks) |
| RNF-07 | Desempenho | Login e troca de organização respondem em até 500 ms no p95, com 50 usuários simultâneos | Teste de carga simples antes de sair da Fase 1 |
| RNF-08 | Disponibilidade | Meta de 99,5% ao mês no MVP. Backup diário do banco, retenção de 30 dias, restauração testada pelo menos uma vez | Relatório de teste de restauração |
| RNF-09 | Observabilidade | Logs estruturados (JSON) com ID de correlação por requisição; métricas de login com sucesso e falha | Inspeção dos logs no ambiente de homologação |
| RNF-10 | Testabilidade | Cobertura mínima de 80% nas regras de domínio e autorização do módulo A; 100% das linhas da matriz de permissões cobertas por teste | Relatório de cobertura no CI |
| RNF-11 | API | API documentada em OpenAPI, gerada a partir do código e versionada (/v1) | Contrato publicado e validado no CI |
| RNF-12 | Acessibilidade e idioma | Telas de cadastro e login seguem WCAG 2.1 AA; interface em português do Brasil | Auditoria automatizada (axe) |
| RNF-13 | Rastreabilidade | Todo commit e pull request referencia um RF, RNF ou ADR | Verificação no template de PR |

### Por que isso importa

Repare que o RNF-04 pede duas camadas de defesa. Isso se chama defesa em profundidade: assume-se que qualquer camada pode falhar, então nenhuma é a única barreira. Em segurança, a pergunta certa não é "meu código está certo?", e sim "o que acontece quando ele estiver errado?".

## Critérios de aceitação verificáveis

Os critérios estão no formato Dado, Quando, Então (Gherkin). Cada um vira, na Fase 1, pelo menos um teste automatizado escrito antes do código (TDD), e a funcionalidade só é aceita quando todos os seus critérios passam no CI.

| ID | Requisito | Dado | Quando | Então |
| --- | --- | --- | --- | --- |
| CA-01 | RF-01 | um visitante sem conta | se cadastra com e-mail válido e senha de 10+ caracteres | a conta fica pendente, um e-mail de confirmação é enviado e o login é recusado até a confirmação |
| CA-02 | RF-01, RNF-01 | uma senha que consta em lista de senhas vazadas | o visitante tenta se cadastrar com ela | o cadastro é recusado com mensagem explicando o motivo |
| CA-03 | RF-03 | um e-mail que não existe na base | alguém pede recuperação de senha | a resposta é idêntica à de um e-mail existente, e nenhum e-mail é enviado |
| CA-04 | RF-03 | um link de recuperação já usado ou vencido | a pessoa tenta usá-lo | a troca é recusada e o link não funciona de novo |
| CA-05 | RF-04 | um usuário logado em dois dispositivos | troca a senha em um deles | a sessão do outro dispositivo é encerrada na próxima requisição |
| CA-06 | RNF-03 | uma conta existente | ocorrem 5 falhas de login em 15 minutos | a 6ª tentativa sofre atraso, e o evento fica na auditoria |
| CA-07 | RF-06 | um usuário confirmado | cria uma organização | ele se torna o único Owner, e a criação fica na auditoria |
| CA-08 | RF-06 | uma organização com um único Owner | esse Owner tenta sair ou rebaixar o próprio papel | a operação é recusada |
| CA-09 | RF-08 | um convite com papel Athlete emitido há mais de 7 dias | o convidado clica no link | o convite é recusado como expirado |
| CA-10 | RF-08, RF-10 | um usuário com papel Coach | tenta convidar alguém como Coach ou Owner | a operação é negada |
| CA-11 | RF-09 | um Coach logado | o Owner remove o vínculo dele | a próxima requisição do Coach àquela organização é negada |
| CA-12 | RF-07 | uma pessoa com vínculo de Athlete na org. X e de Coach na org. Y | troca a organização ativa de X para Y | passa a ter as permissões de Coach só em Y, sem novo login |
| CA-13 | RF-11, RNF-04 | um Coach da org. X e um atleta da org. Y | o Coach requisita o perfil do atleta de Y pelo ID | a resposta é "não encontrado", e a tentativa fica na auditoria |
| CA-14 | RNF-04 | uma consulta ao banco sem o contexto de tenant definido (simulando um bug) | a consulta é executada | nenhuma linha de dados de organização é retornada |
| CA-15 | RF-12 | uma nova versão da Política de Privacidade | um usuário faz login | ele precisa aceitar a nova versão antes de continuar, e o aceite é registrado com a versão |
| CA-16 | RF-13 | um usuário logado | pede a exportação dos seus dados | recebe um arquivo JSON com perfil, vínculos e consentimentos, e a exportação fica na auditoria |
| CA-17 | RF-14 | um usuário que pediu exclusão | o prazo de processamento termina | e-mail e nome não estão mais no banco (anonimizados), e ele não consegue fazer login |
| CA-18 | RF-15, RNF-05 | toda a suíte de testes executada | os logs gerados são varridos | nenhum contém senha, token ou hash de senha |
| CA-19 | RF-16 | uma organização suspensa | um membro tenta entrar no contexto dela | o acesso é negado com mensagem de organização suspensa |
| CA-20 | RF-10 | a matriz de permissões | o CI executa | existe um teste para cada célula da matriz (permitido e negado) |
| CA-21 | RF-02 | um usuário logado | faz logout e depois reutiliza o cookie de sessão antigo | a requisição é tratada como não autenticada, porque a sessão foi invalidada no servidor |
| CA-22 | RF-05 | um usuário com MFA ativado | informa e-mail e senha corretos, mas um código TOTP inválido | o login é recusado, nenhuma sessão é criada e a falha fica na auditoria |
| CA-23 | RF-17 | uma conta do Vem Correr com e-mail ainda não confirmado | alguém entra com uma conta Google do mesmo e-mail | a conta existente não é vinculada nem acessada |
| CA-24 | RF-17 | uma conta confirmada e um Google com `email_verified=true` no mesmo e-mail | a pessoa entra com o Google | as contas são vinculadas, a sessão é criada no servidor e o login fica na auditoria |
| CA-25 | RF-17 | uma pessoa sem conta | entra com o Google pela primeira vez | a conta é criada confirmada e só pode ser usada depois do aceite dos Termos e da Política |

### Por que isso importa

Um critério bom é binário: passa ou não passa, sem discussão. "O login deve ser seguro" não é critério; CA-06 é. Repare também que vários critérios testam o caminho negativo (o que deve ser recusado). Em sistemas de identidade, a maior parte dos bugs graves mora aí.
