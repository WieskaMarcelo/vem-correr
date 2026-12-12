# Método de trabalho

> Fonte: especificação da Fase 0, aprovada por Marcelo em 2026-12-12. Mudanças passam por pull request.

1. **SDD:** nenhuma implementação sem RF, RNF e CA aprovados.
2. **TDD quando aplicável:** regras de domínio, autorização e isolamento começam pelo teste que falha. Telas e código de integração podem ter testes escritos junto.
3. **ADR:** toda decisão difícil de reverter vira ADR antes do código.
4. **Clean Architecture e SOLID:** o domínio não depende de framework, banco nem HTTP.
5. **CI/CD com quality gates:** um pull request só entra se passar em lint, checagem de tipos, testes, cobertura mínima, testes de isolamento, varredura de segredos e de dependências vulneráveis.
6. **Relatório por entrega:** cada etapa fecha com o relatório obrigatório (objetivo, trabalho, arquivos, decisões, evidências, problemas, riscos, critérios, estado final, próxima etapa).

## Diretriz para o módulo de IA (fase futura)

Registrada aqui apenas como princípio, sem requisitos ainda: a IA será um módulo separado, que acessa os outros módulos por interfaces (podendo expô-las como servidor MCP), com agentes e RAG como componentes trocáveis, orçamento de custo por organização, registro de consumo de tokens e uma suíte de avaliação das respostas antes de cada mudança de modelo ou prompt. A IA respeita o mesmo isolamento de tenant e o mesmo RBAC que o resto do sistema.

## Referências de mercado

Treinus e Strava são referências de funcionalidade (gestão de assessoria e rede social esportiva, respectivamente). O Vem Correr não copia código, textos, identidade visual nem outros elementos de propriedade intelectual desses produtos.
