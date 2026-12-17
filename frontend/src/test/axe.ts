import axe from 'axe-core';
import { expect } from 'vitest';

/**
 * Auditoria automática de acessibilidade (RNF-12) com axe-core, regras WCAG 2.x A e AA.
 * O jsdom não calcula layout, então contraste de cor fica para a auditoria no
 * navegador real (ver docs/reports da etapa).
 */
export async function expectNoAxeViolations(container: Element) {
  const result = await axe.run(container, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    rules: { 'color-contrast': { enabled: false } },
  });
  const summary = result.violations.map((violation) => `${violation.id}: ${violation.help}`);
  expect(summary).toEqual([]);
}
