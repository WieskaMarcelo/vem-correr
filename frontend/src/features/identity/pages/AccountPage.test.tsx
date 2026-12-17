import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../../test/axe';
import { ANONYMOUS, AUTHENTICATED, installFakeApi } from '../../../test/fakeApi';
import { renderRoute } from '../../../test/renderRoute';

describe('Área da conta', () => {
  it('sem sessão, manda para o login e volta depois de entrar', async () => {
    installFakeApi(ANONYMOUS);
    const { router } = renderRoute('/conta');

    expect(await screen.findByRole('heading', { name: 'Entrar' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/entrar');
    expect(router.state.location.state).toEqual({ from: '/conta' });
  });

  it('mostra os dados da pessoa e sai (logout)', async () => {
    const api = installFakeApi({
      ...AUTHENTICATED,
      'DELETE /v1/identity/sessions/current': { status: 204 },
    });
    const { router, container } = renderRoute('/conta');

    expect(await screen.findByRole('heading', { name: 'Olá, Ana Teste' })).toBeInTheDocument();
    expect(screen.getByText('ana@exemplo.com')).toBeInTheDocument();
    await expectNoAxeViolations(container);

    await userEvent.setup().click(screen.getByRole('button', { name: 'Sair' }));

    expect(await screen.findByRole('link', { name: 'Entrar' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/');
    expect(api.calls.at(-1)).toMatchObject({ method: 'DELETE' });
  });

  it('avisa se o logout falhar', async () => {
    installFakeApi({
      ...AUTHENTICATED,
      'DELETE /v1/identity/sessions/current': { status: 500 },
    });
    renderRoute('/conta');

    await userEvent.setup().click(await screen.findByRole('button', { name: 'Sair' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });

  it('mostra erro se não conseguir verificar a sessão', async () => {
    installFakeApi({ 'GET /v1/identity/me': { status: 500 } });
    renderRoute('/conta');

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });
});
