import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../../test/axe';
import { ANONYMOUS, installFakeApi } from '../../../test/fakeApi';
import { renderRoute } from '../../../test/renderRoute';

describe('Página de confirmação de e-mail (RF-01)', () => {
  it('confirma com o token do link uma única vez', async () => {
    const api = installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/email-verifications': {
        status: 200,
        body: { detail: 'E-mail confirmado. Sua conta está ativa.' },
      },
    });
    const { container } = renderRoute('/confirmar-email?token=abc123');

    expect(await screen.findByText('E-mail confirmado. Sua conta está ativa.')).toHaveAttribute(
      'role',
      'status',
    );
    expect(screen.getAllByRole('link', { name: 'Entrar' })).toHaveLength(2);
    const confirmations = api.calls.filter((call) => call.path.endsWith('email-verifications'));
    expect(confirmations).toEqual([
      { method: 'POST', path: '/v1/identity/email-verifications', body: { token: 'abc123' } },
    ]);
    await expectNoAxeViolations(container);
  });

  it('com link vencido, explica e oferece um novo link (CA-04)', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/email-verifications': {
        status: 400,
        body: { detail: 'O link de confirmação expirou.', code: 'expired_verification_token' },
      },
    });
    renderRoute('/confirmar-email?token=velho');

    expect(await screen.findByRole('alert')).toHaveTextContent('expirou');
    expect(screen.getByRole('heading', { name: 'Pedir um novo link' })).toBeInTheDocument();
  });

  it('sem token no endereço, não chama a API', async () => {
    const api = installFakeApi(ANONYMOUS);
    renderRoute('/confirmar-email');

    expect(await screen.findByRole('alert')).toHaveTextContent('Link de confirmação inválido.');
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('erro do servidor não oferece reenvio', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/email-verifications': { status: 500 },
    });
    renderRoute('/confirmar-email?token=abc');

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
    expect(screen.queryByRole('heading', { name: 'Pedir um novo link' })).not.toBeInTheDocument();
  });
});
