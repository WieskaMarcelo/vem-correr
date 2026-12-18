import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../../test/axe';
import { ANA, ANONYMOUS, AUTHENTICATED, installFakeApi } from '../../../test/fakeApi';
import { renderRoute } from '../../../test/renderRoute';

async function submitLogin(password = 'uma frase longa e segura') {
  const user = userEvent.setup();
  await user.type(await screen.findByLabelText('E-mail'), 'ana@exemplo.com');
  await user.type(screen.getByLabelText('Senha'), password);
  await user.click(screen.getByRole('button', { name: 'Entrar' }));
  return user;
}

describe('Página de login (RF-02)', () => {
  it('entra e leva para a área da conta (CA-01)', async () => {
    const api = installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': { status: 200, body: { user: ANA } },
      'GET /v1/identity/organizations': { status: 200, body: { organizations: [] } },
    });
    const { router } = renderRoute('/entrar');

    await submitLogin();

    expect(await screen.findByRole('heading', { name: 'Olá, Ana Teste' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/conta');
    expect(api.calls.find((call) => call.method === 'POST')?.body).toEqual({
      email: 'ana@exemplo.com',
      password: 'uma frase longa e segura',
    });
  });

  it('mostra a mensagem única de credenciais inválidas e limpa a senha', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': {
        status: 401,
        body: { detail: 'E-mail ou senha incorretos.', code: 'invalid_credentials' },
      },
    });
    renderRoute('/entrar');

    await submitLogin();

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.');
    expect(screen.getByLabelText('Senha')).toHaveValue('');
  });

  it('explica o bloqueio temporário com o tempo de espera (CA-06)', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': {
        status: 429,
        body: { detail: 'Muitas tentativas.', code: 'too_many_login_attempts' },
        headers: { 'Retry-After': '120' },
      },
    });
    renderRoute('/entrar');

    await submitLogin();

    expect(await screen.findByRole('alert')).toHaveTextContent('tente de novo em 2 minutos');
  });

  it('mostra segundos quando a espera é curta', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': {
        status: 429,
        body: { detail: 'Muitas tentativas.', code: 'too_many_login_attempts' },
        headers: { 'Retry-After': '30' },
      },
    });
    renderRoute('/entrar');

    await submitLogin();

    expect(await screen.findByRole('alert')).toHaveTextContent('tente de novo em 30 segundos');
  });

  it('oferece reenvio do link quando o e-mail não foi confirmado (CA-21)', async () => {
    const api = installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': {
        status: 403,
        body: { detail: 'Confirme seu e-mail antes de entrar.', code: 'email_not_verified' },
      },
      'POST /v1/identity/verification-resends': {
        status: 202,
        body: { detail: 'Se os dados estiverem corretos, enviaremos um link.' },
      },
    });
    renderRoute('/entrar');

    const user = await submitLogin();
    expect(await screen.findByRole('alert')).toHaveTextContent('Confirme seu e-mail');

    expect(screen.getByLabelText('E-mail da conta')).toHaveValue('ana@exemplo.com');
    await user.click(screen.getByRole('button', { name: 'Enviar novo link' }));

    expect(await screen.findByRole('status')).toHaveTextContent('enviaremos um link');
    expect(api.calls.at(-1)).toMatchObject({
      path: '/v1/identity/verification-resends',
      body: { email: 'ana@exemplo.com' },
    });
  });

  it('pede e-mail e senha antes de chamar a API', async () => {
    const api = installFakeApi(ANONYMOUS);
    renderRoute('/entrar');

    await userEvent.setup().click(await screen.findByRole('button', { name: 'Entrar' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Informe e-mail e senha.');
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('quem já tem sessão vai direto para a conta', async () => {
    installFakeApi(AUTHENTICATED);
    const { router } = renderRoute('/entrar');

    expect(await screen.findByRole('heading', { name: 'Olá, Ana Teste' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/conta');
  });

  it('não tem violações de acessibilidade detectáveis (RNF-12)', async () => {
    installFakeApi(ANONYMOUS);
    const { container } = renderRoute('/entrar');
    await screen.findByLabelText('E-mail');
    await expectNoAxeViolations(container);
  });
});

describe('Limite por IP (RNF-03)', () => {
  it('mostra a mensagem do servidor quando a rede passou do limite', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/sessions': {
        status: 429,
        body: {
          detail: 'Muitos pedidos vindos da sua rede. Por segurança, tente de novo em 15 minutos.',
          code: 'too_many_requests',
        },
        headers: { 'Retry-After': '900' },
      },
    });
    renderRoute('/entrar');

    await submitLogin();

    expect(await screen.findByRole('alert')).toHaveTextContent('tente de novo em 15 minutos');
  });
});
