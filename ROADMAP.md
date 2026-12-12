# ROADMAP

Cada fase tem critérios de entrada e saída. Nenhuma fase avança sem evidências verificáveis e sem autorização do Marcelo.

| Fase | Módulos | Entrega verificável | Status |
| --- | --- | --- | --- |
| 0. Especificação | nenhum | Especificação aprovada | Concluída em 2026-12-12 ([relatório](docs/reports/2026-12-12-fase-0.md)) |
| 1. Fundação | A. Identidade e autenticação | Cadastro, login, organizações, convites, papéis, isolamento entre tenants, LGPD básica, CI com testes | Em andamento (autorizada em 2026-12-12) |
| 2. Pessoas | B. Atletas, C. Treinadores | Perfis, vínculo treinador e atleta, dados de saúde com consentimento | Não iniciada |
| 3. Treino | D. Prescrição, E. Registro de atividades | Plano semanal; registro manual de execução | Não iniciada |
| 4. Desempenho | G. Indicadores | Aderência ao plano, volume semanal, evolução do ritmo | Não iniciada |

Fora do MVP, com o motivo em [`docs/product/vision.md`](docs/product/vision.md): F. GPS, H. Rede social, I. Comunidades, J. Desafios, K. IA, L. Integrações, M. Pagamentos, N. Administração SaaS completa.

## Fase 1: Fundação

**Entrada (atendida):** especificação aprovada; repositório criado; autorização explícita.

**Saída:**

- [ ] RF-01 a RF-16 implementados, cada um coberto pelos seus CA (CA-01 a CA-22) em testes automatizados.
- [ ] RNF-01 a RNF-13 verificados conforme a coluna "Como verificar" de `docs/requirements/identity.md`.
- [ ] Pipeline de CI com quality gates obrigatório para merge.
- [ ] Teste de restauração de backup realizado (RNF-08).
- [ ] Relatório da fase e autorização para a Fase 2.

**Pendência herdada da Fase 0:** validar o problema com 3 a 5 treinadores antes de iniciar a Fase 2.
