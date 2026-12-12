# Riscos

> Fonte: especificação da Fase 0, aprovada por Marcelo em 2026-12-12. Mudanças passam por pull request.

O maior risco do projeto é de escopo, e não técnico: 14 módulos para uma pessoa em formação. Os demais riscos estão abaixo, do mais grave para o menos grave.

| Risco | Impacto | Probabilidade | Mitigação |
| --- | --- | --- | --- |
| Vazamento de dados entre organizações | Crítico (LGPD, confiança) | Média | ADR-002 com RLS; suíte de isolamento obrigatória no CI (CA-13, CA-14) |
| Falha de segurança na autenticação própria | Alto | Média | OWASP ASVS nível 2; auditoria antes de produção; porta para trocar por provedor (ADR-003) |
| Expansão de escopo (começar GPS, social ou IA antes do núcleo) | Alto (projeto não termina) | Alta | Lista do que fica fora, com gatilhos; nenhuma fase avança sem sua autorização |
| Problema mal validado (assessorias não querem trocar de ferramenta) | Alto (produto sem uso) | Média | Entrevistar 3 a 5 treinadores antes da Fase 2 |
| Tratamento inadequado de dados de saúde (dado sensível, art. 11 da LGPD) | Alto | Média | Consentimento específico já previsto (RF-12); inventário de dados antes da Fase 2 |
| Documentação desatualizada em relação ao código | Médio | Alta | Documentos versionados no repositório; PR exige referência a RF ou ADR (RNF-13) |
| Excesso de processo para uma equipe de uma pessoa | Médio (lentidão, desmotivação) | Média | Templates curtos; revisar o processo ao fim da Fase 1 |
| Dependência de terceiros nas integrações futuras (APIs de Strava e Garmin mudam regras) | Médio | Média | Integrações atrás de adaptadores; nenhuma funcionalidade central depende delas |
