import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../test/axe';
import { ANONYMOUS, installFakeApi } from '../test/fakeApi';
import { renderRoute } from '../test/renderRoute';

describe('Páginas públicas', () => {
  it('a página inicial apresenta o produto e leva ao cadastro', async () => {
    installFakeApi(ANONYMOUS);
    const { container } = renderRoute('/');

    expect(screen.getByRole('heading', { level: 1, name: /Treino prescrito/ })).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'Criar conta' })[0]).toHaveAttribute(
      'href',
      '/cadastro',
    );
    expect(document.title).toBe('Início · Vem Correr');
    await expectNoAxeViolations(container);
  });

  it('endereço desconhecido mostra a página 404', async () => {
    installFakeApi(ANONYMOUS);
    const { container } = renderRoute('/nao-existe');

    expect(screen.getByRole('heading', { name: 'Página não encontrada' })).toBeInTheDocument();
    await expectNoAxeViolations(container);
  });
});
