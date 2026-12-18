import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { AUTHENTICATED, installFakeApi } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const ROTA = '/v1/identity/organizations';
const ZETA = { id: 'o-2', name: 'Zeta Run', role: 'owner' };
const ALFA = { id: 'o-1', name: 'Alfa Corredores', role: 'athlete' };

describe('Suas organizações (RF-06)', () => {
  it('lista as organizações com o papel da pessoa', async () => {
    installFakeApi({
      ...AUTHENTICATED,
      [`GET ${ROTA}`]: { status: 200, body: { organizations: [ALFA, ZETA] } },
    });
    const { container } = renderRoute('/conta');

    const lista = await screen.findByRole('list', { name: 'Suas organizações' });
    const itens = within(lista).getAllByRole('listitem');
    expect(itens.map((item) => item.textContent)).toEqual([
      'Alfa CorredoresAtleta',
      'Zeta RunOwner',
    ]);
    await expectNoAxeViolations(container);
  });

  it('sem organizações, explica o que fazer', async () => {
    installFakeApi(AUTHENTICATED);
    renderRoute('/conta');

    expect(
      await screen.findByText(/ainda não participa de nenhuma organização/),
    ).toBeInTheDocument();
  });

  it('cria uma organização e a pessoa aparece como Owner (CA-07)', async () => {
    const api = installFakeApi({
      ...AUTHENTICATED,
      [`GET ${ROTA}`]: { status: 200, body: { organizations: [ZETA] } },
      [`POST ${ROTA}`]: (body) => ({
        status: 201,
        body: { id: 'o-3', name: (body as { name: string }).name.trim(), role: 'owner' },
      }),
    });
    const { container } = renderRoute('/conta');
    const user = userEvent.setup();
    await screen.findByText('Zeta Run');

    await user.type(screen.getByLabelText('Nome da organização'), 'Assessoria Vem ');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Organização "Assessoria Vem" criada. Você é o Owner.',
    );
    const nomes = within(screen.getByRole('list', { name: 'Suas organizações' }))
      .getAllByRole('listitem')
      .map((item) => item.firstChild?.textContent);
    expect(nomes).toEqual(['Assessoria Vem', 'Zeta Run']);
    expect(screen.getByLabelText('Nome da organização')).toHaveValue('');
    expect(api.calls.at(-1)).toMatchObject({ method: 'POST', body: { name: 'Assessoria Vem ' } });
    await expectNoAxeViolations(container);
  });

  it('não envia com o nome vazio', async () => {
    const api = installFakeApi(AUTHENTICATED);
    renderRoute('/conta');
    const user = userEvent.setup();

    await user.click(await screen.findByRole('button', { name: 'Criar organização' }));

    expect(screen.getByLabelText('Nome da organização')).toHaveAccessibleDescription(
      'Informe o nome da organização.',
    );
    expect(api.calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('mostra no campo o erro de nome vindo do servidor', async () => {
    installFakeApi({
      ...AUTHENTICATED,
      [`POST ${ROTA}`]: {
        status: 422,
        body: {
          detail: 'Informe um nome de organização com 2 a 120 caracteres.',
          code: 'invalid_organization_name',
        },
      },
    });
    renderRoute('/conta');
    const user = userEvent.setup();

    await user.type(await screen.findByLabelText('Nome da organização'), 'A');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByText(/com 2 a 120 caracteres/)).toBeInTheDocument();
    expect(screen.getByLabelText('Nome da organização')).toHaveAttribute('aria-invalid', 'true');
  });

  it('avisa quando o servidor falha ao criar', async () => {
    installFakeApi({ ...AUTHENTICATED, [`POST ${ROTA}`]: { status: 500 } });
    renderRoute('/conta');
    const user = userEvent.setup();

    await user.type(await screen.findByLabelText('Nome da organização'), 'Assessoria Vem');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });

  it('avisa quando não consegue carregar a lista', async () => {
    installFakeApi({ ...AUTHENTICATED, [`GET ${ROTA}`]: { status: 500 } });
    renderRoute('/conta');

    expect(await screen.findByRole('alert')).toHaveTextContent(
      /Não foi possível carregar suas organizações/,
    );
  });
});
