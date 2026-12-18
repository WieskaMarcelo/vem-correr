import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { ANONYMOUS, AUTHENTICATED, installFakeApi } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const ACCEPT = 'POST /v1/identity/invitation-acceptances';

describe('Aceitar convite', () => {
  it('sem sessão, leva ao login e volta para o mesmo link', async () => {
    installFakeApi(ANONYMOUS);
    const { container, router } = renderRoute('/convite?token=abc');

    const entrar = await screen.findByRole('link', { name: 'Entrar e aceitar' });
    expect(screen.getByRole('link', { name: 'Crie sua conta' })).toBeInTheDocument();
    await expectNoAxeViolations(container);

    await userEvent.setup().click(entrar);

    expect(router.state.location.pathname).toBe('/entrar');
    expect(router.state.location.state).toEqual({ from: '/convite?token=abc' });
  });

  it('com sessão, aceita com um clique e mostra a organização e o papel', async () => {
    const api = installFakeApi({
      ...AUTHENTICATED,
      [ACCEPT]: { status: 200, body: { id: 'o-1', name: 'Pace Certo', role: 'coach' } },
    });
    const { container } = renderRoute('/convite?token=abc');

    expect(await screen.findByText('ana@exemplo.com')).toBeInTheDocument();
    await expectNoAxeViolations(container);
    await userEvent.setup().click(screen.getByRole('button', { name: 'Aceitar convite' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Você agora faz parte de Pace Certo como Treinador(a).',
    );
    expect(api.calls.at(-1)).toMatchObject({ method: 'POST', body: { token: 'abc' } });
    expect(screen.getByRole('link', { name: 'Ir para Minhas organizações' })).toBeInTheDocument();
  });

  it('mostra o motivo quando o convite não vale (CA-09)', async () => {
    installFakeApi({
      ...AUTHENTICATED,
      [ACCEPT]: {
        status: 400,
        body: {
          detail: 'Este convite venceu. Peça um novo convite a quem convidou você.',
          code: 'expired_invitation',
        },
      },
    });
    renderRoute('/convite?token=abc');

    await userEvent.setup().click(await screen.findByRole('button', { name: 'Aceitar convite' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Este convite venceu.');
  });

  it('link sem token é recusado', async () => {
    installFakeApi(AUTHENTICATED);
    renderRoute('/convite');
    expect(await screen.findByRole('alert')).toHaveTextContent('Link de convite inválido.');
  });

  it('mostra erro se não conseguir verificar a sessão', async () => {
    installFakeApi({ 'GET /v1/identity/me': { status: 500 } });
    renderRoute('/convite?token=abc');
    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });
});
