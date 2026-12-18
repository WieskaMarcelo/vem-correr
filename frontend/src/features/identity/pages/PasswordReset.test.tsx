import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../../test/axe';
import { ANONYMOUS, AUTHENTICATED, installFakeApi } from '../../../test/fakeApi';
import { renderRoute } from '../../../test/renderRoute';

const UNIFORM = 'Se existir uma conta com este e-mail, enviaremos um link.';
const NOVA = 'outra frase longa para correr';

describe('Esqueci minha senha (RF-03)', () => {
  it('o login leva à página de recuperação', async () => {
    installFakeApi(ANONYMOUS);
    const { router } = renderRoute('/entrar');

    await userEvent.setup().click(await screen.findByRole('link', { name: 'Esqueci minha senha' }));

    expect(router.state.location.pathname).toBe('/esqueci-senha');
  });

  it('pede o link e mostra a resposta uniforme (CA-03)', async () => {
    const api = installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/password-resets': { status: 202, body: { detail: UNIFORM } },
    });
    const { container } = renderRoute('/esqueci-senha');
    await expectNoAxeViolations(container);
    const user = userEvent.setup();

    await user.type(screen.getByLabelText('E-mail'), 'ana@exemplo.com');
    await user.click(screen.getByRole('button', { name: 'Enviar link' }));

    expect(await screen.findByText(UNIFORM)).toHaveAttribute('role', 'status');
    expect(api.calls.at(-1)).toEqual({
      method: 'POST',
      path: '/v1/identity/password-resets',
      body: { email: 'ana@exemplo.com' },
    });
  });

  it('pede o e-mail antes de chamar a API', async () => {
    const api = installFakeApi(ANONYMOUS);
    renderRoute('/esqueci-senha');

    await userEvent.setup().click(screen.getByRole('button', { name: 'Enviar link' }));

    expect(screen.getByLabelText('E-mail')).toHaveAccessibleDescription(
      'Informe o e-mail da sua conta.',
    );
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('mostra erro quando o servidor falha', async () => {
    installFakeApi({ ...ANONYMOUS, 'POST /v1/identity/password-resets': { status: 500 } });
    renderRoute('/esqueci-senha');
    const user = userEvent.setup();

    await user.type(screen.getByLabelText('E-mail'), 'ana@exemplo.com');
    await user.click(screen.getByRole('button', { name: 'Enviar link' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });
});

describe('Criar nova senha (RF-03, RF-04)', () => {
  async function preencher(senha = NOVA, repetida = NOVA) {
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Nova senha'), senha);
    await user.type(screen.getByLabelText('Repita a nova senha'), repetida);
    await user.click(screen.getByRole('button', { name: 'Salvar nova senha' }));
  }

  it('troca a senha com o token do link, que sai da barra de endereço', async () => {
    const api = installFakeApi({
      ...AUTHENTICATED,
      'POST /v1/identity/password-reset-confirmations': {
        status: 200,
        body: { detail: 'Senha alterada. Entre com a nova senha.' },
      },
    });
    window.history.replaceState(null, '', '/redefinir-senha?token=abc');
    const { container } = renderRoute('/redefinir-senha?token=abc');
    await expectNoAxeViolations(container);

    await preencher();

    expect(await screen.findByRole('heading', { name: 'Senha alterada' })).toBeInTheDocument();
    expect(api.calls.at(-1)).toEqual({
      method: 'POST',
      path: '/v1/identity/password-reset-confirmations',
      body: { token: 'abc', password: NOVA },
    });
    expect(window.location.search).toBe('');
    // A sessão deste navegador também foi encerrada no servidor.
    expect(screen.getByRole('link', { name: 'Criar conta' })).toBeInTheDocument();
  });

  it('confere se as duas senhas são iguais antes de enviar', async () => {
    const api = installFakeApi(ANONYMOUS);
    renderRoute('/redefinir-senha?token=abc');

    await preencher(NOVA, 'outra coisa qualquer');

    expect(screen.getByLabelText('Repita a nova senha')).toHaveAccessibleDescription(
      'As senhas não são iguais.',
    );
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('mostra no campo a recusa de senha vazada', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/password-reset-confirmations': {
        status: 422,
        body: { detail: 'Esta senha já apareceu em vazamentos.', code: 'breached_password' },
      },
    });
    renderRoute('/redefinir-senha?token=abc');

    await preencher();

    expect(await screen.findByLabelText('Nova senha')).toHaveAccessibleDescription(
      /apareceu em vazamentos/,
    );
  });

  it('link usado ou vencido oferece um novo link (CA-04)', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/password-reset-confirmations': {
        status: 400,
        body: { detail: 'Este link venceu.', code: 'expired_password_reset_token' },
      },
    });
    renderRoute('/redefinir-senha?token=velho');

    await preencher();

    expect(await screen.findByRole('alert')).toHaveTextContent('Este link venceu.');
    expect(screen.getByRole('link', { name: 'Pedir um novo link' })).toHaveAttribute(
      'href',
      '/esqueci-senha',
    );
  });

  it('sem token no endereço, pede um novo link', async () => {
    installFakeApi(ANONYMOUS);
    renderRoute('/redefinir-senha');

    expect(await screen.findByRole('alert')).toHaveTextContent('Link de redefinição inválido.');
  });

  it('erro inesperado aparece como alerta geral', async () => {
    installFakeApi({
      ...ANONYMOUS,
      'POST /v1/identity/password-reset-confirmations': { status: 500 },
    });
    renderRoute('/redefinir-senha?token=abc');

    await preencher();

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });

  it('pede a nova senha antes de enviar', async () => {
    installFakeApi(ANONYMOUS);
    renderRoute('/redefinir-senha?token=abc');

    await userEvent.setup().click(screen.getByRole('button', { name: 'Salvar nova senha' }));

    expect(screen.getByLabelText('Nova senha')).toHaveAccessibleDescription(/Crie uma nova senha/);
  });
});
