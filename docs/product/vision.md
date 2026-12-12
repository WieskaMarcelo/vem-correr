# Visão, personas e escopo do MVP

> Fonte: especificação da Fase 0, aprovada por Marcelo em 2026-12-12. Mudanças passam por pull request.

## Visão do produto e problema

O Vem Correr é uma plataforma SaaS onde assessorias esportivas prescrevem treinos, acompanham o desempenho dos seus atletas e mantêm uma comunidade ativa, tudo em um único lugar.

### O problema

Hoje, uma assessoria de corrida típica opera com ferramentas espalhadas: planilhas para a periodização, WhatsApp para enviar treinos e cobrar feedback, um app de corrida (como Strava ou Garmin Connect) para ver as atividades e um sistema separado, ou nenhum, para cobrança. Isso gera três dores concretas:

1. **Para o treinador:** tempo perdido copiando dados entre ferramentas e dificuldade de saber quem treinou, quem faltou e quem está em risco de lesão ou de abandono.
2. **Para o atleta:** o treino chega em mensagem solta, sem histórico organizado e sem ver a evolução em relação ao que foi prescrito.
3. **Para o dono da assessoria:** sem visão de negócio (atletas ativos, inadimplência, retenção) e com dados pessoais e de saúde espalhados em celulares, sem controle de acesso, o que é um risco direto perante a LGPD.

> **Hipótese a validar:** este diagnóstico vem da descrição do projeto e de como o mercado costuma funcionar, não de entrevistas. Antes da Fase 1, o ideal é conversar com 3 a 5 treinadores reais. Sua experiência comercial em vendas consultivas é exatamente a habilidade certa para isso.

### A proposta de valor

O treinador prescreve, o atleta executa e registra, e os dois enxergam o planejado contra o realizado. A camada social (feed, comunidades, desafios) entra depois, como mecanismo de engajamento e retenção, e não como o produto central.

### Por que isso importa

A constituição lista 14 módulos, do GPS à inteligência artificial. Um erro comum em projetos novos é tentar construir todos ao mesmo tempo e não terminar nenhum. Definir o problema principal (a operação da assessoria) é o que permite dizer "não agora" para o resto com critério, e não por gosto.

## Personas

O MVP atende três personas primárias, todas dentro de uma assessoria esportiva. As demais personas da constituição ficam registradas como secundárias, para fases futuras.

| Persona | Quem é | O que precisa | Dor principal hoje |
| --- | --- | --- | --- |
| **Carla, dona da assessoria** (Owner) | Treinadora e empresária, 120 atletas, 3 treinadores contratados | Cadastrar a equipe, controlar quem acessa o quê, ver os números do negócio | Dados dos atletas em celulares pessoais dos treinadores; sem controle quando um treinador sai |
| **Rafael, treinador** (Coach) | Educador físico, acompanha 40 atletas da Carla | Prescrever treinos, ver quem executou, dar feedback | Monta treino em planilha e envia um por um no WhatsApp |
| **Ana, atleta amadora** (Athlete) | Corre 4 vezes por semana, quer fazer a primeira meia maratona | Ver o treino do dia, registrar o que fez, enxergar a evolução | Treinos perdidos no histórico do WhatsApp; não sabe se está evoluindo |

Personas secundárias (fora do MVP): atleta profissional, ciclista, praticante de musculação, personal trainer autônomo, academia, clube e o administrador da plataforma (nós, operando o SaaS).

### Por que isso importa

Personas transformam "o usuário" em pessoas com objetivos diferentes, e cada uma vira um papel no controle de acesso (RBAC). Repare que Carla, Rafael e Ana mapeiam diretamente nos papéis Owner, Coach e Athlete do módulo de Identidade. Ou seja, a modelagem de segurança nasce aqui, e não no código.

Repare também que a Ana pode treinar em duas assessorias ao mesmo tempo (corrida e musculação, por exemplo). Esse detalhe muda o modelo de dados: uma pessoa não "pertence" a um tenant, ela tem vínculos com tenants. Isso aparece no RF-07.

## Escopo do MVP

O MVP proposto é o ciclo mínimo de uma assessoria: entrar com segurança, cadastrar a equipe e os atletas, prescrever treinos, registrar a execução e comparar planejado contra realizado. São 5 dos 14 módulos, entregues em 4 fases após esta.

| Fase | Módulos da constituição | Entrega verificável |
| --- | --- | --- |
| 0. Especificação | nenhum (documentação) | Este documento aprovado |
| 1. Fundação | A. Identidade e autenticação | Cadastro, login, organizações, convites, papéis, isolamento entre tenants, LGPD básica, CI com testes |
| 2. Pessoas | B. Atletas, C. Treinadores | Perfis, vínculo treinador e atleta, dados de saúde com consentimento |
| 3. Treino | D. Prescrição, E. Registro de atividades | Treinador cria plano semanal; atleta marca como feito e registra distância, tempo e esforço percebido (manual) |
| 4. Desempenho | G. Indicadores | Aderência ao plano, volume semanal, evolução do ritmo |

### O que fica fora e por quê

| Módulo | Motivo para adiar |
| --- | --- |
| F. Rastreamento GPS | Exige app móvel nativo, coleta em segundo plano e tratamento de localização, que é dado de alto risco na LGPD. Atletas já têm relógio ou app que faz isso bem. |
| L. Integrações externas (Strava, Garmin) | É o substituto natural do GPS e o primeiro módulo pós-MVP. Fica fora porque depende de aprovação das APIs de terceiros e de um modelo de atividades já estável (Fase 3). |
| H. Rede social, I. Comunidades, J. Desafios | Servem para reter usuários que já existem. Sem o núcleo de treino funcionando, não há o que socializar. Trazem também moderação de conteúdo, um problema à parte. |
| K. Inteligência artificial | IA útil precisa de dados históricos (treinos e execuções). Depois da Fase 4 haverá dados para, por exemplo, sugerir ajustes de carga ou resumir a semana do atleta. É o lugar natural para seus estudos de LLM, RAG e agentes. |
| M. Assinaturas e pagamentos | No início, poucas assessorias podem ser cobradas manualmente (Pix, boleto). Integrar gateway antes de ter clientes é custo sem retorno. |
| N. Administração SaaS | Entra só o mínimo: criar e suspender organizações por comando administrativo auditado. Painel completo vem depois. |

### Por que isso importa

Um MVP não é "o produto pela metade"; é o menor produto que testa a hipótese principal (assessorias trocariam planilha e WhatsApp por isso?). Cada módulo adiado tem um gatilho claro para voltar ao escopo, o que evita que "fora do MVP" vire "esquecido".

Uma alternativa seria começar pelo atleta individual (estilo app de corrida), sem assessorias. Seria mais simples, porque dispensa multi-tenancy. Recomendo não seguir esse caminho: o modelo de receita de SaaS B2B vem das organizações, e adicionar multi-tenancy depois em um sistema pronto é uma das refatorações mais caras e arriscadas que existem.
