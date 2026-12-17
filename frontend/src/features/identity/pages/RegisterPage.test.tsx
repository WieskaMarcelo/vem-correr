import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../../test/axe';
import { ANONYMOUS, installFakeApi, type Routes } from '../../../test/fakeApi';
import { renderRoute } from '../../../test/renderRoute';

const LEGAL: Routes = {
  'GET /v1/identity/legal-documents': {
    status: 200,
    body: { terms_of_use: 'termos-v1', privacy_policy: 'privacidade-v1' },
  },
};

const UNIFORM = 'Se os dados estiverem corretos, enviaremos um link de confirmação.';

async function fillForm(password = 'uma frase longa e segura') {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Nome'), 'Ana Teste');
  await user.type(screen.getByLabelText('E-mail'), 'ana@exemplo.com');
  await user.type(screen.getByLabelText('Senha'), password);
  return user;
}

describe('Página de cadastro (RF-01)', () => {
  it('envia o cadastro com as versões vigentes dos documentos e mostra a mensagem uniforme', async () => {
    const api = installFakeApi({
      ...ANONYMOUS,
      ...LEGAL,
      'POST /v1/identity/registrations': { status: 202, body: { detail: UNIFORM } },
    });
    renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);

    const user = await fillForm();
    await user.click(screen.getByRole('checkbox', { name: /Li e aceito/ }));
    await user.click(screen.getByRole('button', { name: 'Criar conta' }));

    expect(await screen.findByRole('status')).toHaveTextContent(UNIFORM);
    expect(screen.getByRole('heading', { name: 'Confira seu e-mail' })).toBeInTheDocument();
    expect(api.calls.at(-1)).toEqual({
      method: 'POST',
      path: '/v1/identity/registrations',
      body: {
        name: 'Ana Teste',
        email: 'ana@exemplo.com',
        password: 'uma frase longa e segura',
        accepted_terms_version: 'termos-v1',
        accepted_privacy_version: 'privacidade-v1',
      },
    });
  });

  it('não envia sem o consentimento e explica o motivo (CA-03)', async () => {
    const api = installFakeApi({ ...ANONYMOUS, ...LEGAL });
    renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);

    const user = await fillForm();
    await user.click(screen.getByRole('button', { name: 'Criar conta' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Revise os campos destacados.');
    expect(screen.getByText(/aceite os Termos de Uso/)).toBeInTheDocument();
    expect(screen.getByRole('checkbox', { name: /Li e aceito/ })).toHaveAttribute(
      'aria-invalid',
      'true',
    );
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('aponta campos vazios antes de chamar a API', async () => {
    installFakeApi({ ...ANONYMOUS, ...LEGAL });
    renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);

    await userEvent.setup().click(screen.getByRole('button', { name: 'Criar conta' }));

    expect(screen.getByLabelText('Nome')).toHaveAccessibleDescription('Informe seu nome.');
    expect(screen.getByLabelText('E-mail')).toHaveAccessibleDescription('Informe seu e-mail.');
    expect(screen.getByLabelText('Senha')).toHaveAccessibleDescription(/Crie uma senha/);
  });

  it('mostra no campo de senha a recusa de senha vazada (CA-02)', async () => {
    installFakeApi({
      ...ANONYMOUS,
      ...LEGAL,
      'POST /v1/identity/registrations': {
        status: 422,
        body: {
          detail: 'Esta senha apareceu em vazamentos conhecidos.',
          code: 'breached_password',
        },
      },
    });
    renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);

    const user = await fillForm('senha123456');
    await user.click(screen.getByRole('checkbox', { name: /Li e aceito/ }));
    await user.click(screen.getByRole('button', { name: 'Criar conta' }));

    await waitFor(() => {
      expect(screen.getByLabelText('Senha')).toHaveAccessibleDescription(
        /apareceu em vazamentos conhecidos/,
      );
    });
    expect(screen.getByLabelText('Senha')).toHaveAttribute('aria-invalid', 'true');
  });

  it('mostra erro geral quando a API falha sem código conhecido', async () => {
    installFakeApi({
      ...ANONYMOUS,
      ...LEGAL,
      'POST /v1/identity/registrations': { status: 500, body: { detail: 'Erro interno.' } },
    });
    renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);

    const user = await fillForm();
    await user.click(screen.getByRole('checkbox', { name: /Li e aceito/ }));
    await user.click(screen.getByRole('button', { name: 'Criar conta' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Erro interno.');
  });

  it('avisa quando não consegue carregar os documentos legais', async () => {
    installFakeApi({ ...ANONYMOUS, 'GET /v1/identity/legal-documents': { status: 500 } });
    renderRoute('/cadastro');

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
    expect(screen.getByRole('button', { name: 'Criar conta' })).toBeDisabled();
  });

  it('não tem violações de acessibilidade detectáveis (RNF-12)', async () => {
    installFakeApi({ ...ANONYMOUS, ...LEGAL });
    const { container } = renderRoute('/cadastro');
    await screen.findByText(/termos-v1/);
    await expectNoAxeViolations(container);
  });
});
