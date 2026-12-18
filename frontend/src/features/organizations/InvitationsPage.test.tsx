import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { AUTHENTICATED, installFakeApi, type Routes } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const ORGS = 'GET /v1/identity/organizations';
const LIST = 'GET /v1/identity/invitations';
const INVITE = 'POST /v1/identity/invitations';

const CONVITE = {
  id: 'i-1',
  email: 'bia@exemplo.com',
  role: 'athlete',
  expires_at: '2026-12-25T12:00:00+00:00',
};

function orgs(role: string, active: string | null = 'o-1') {
  return {
    status: 200,
    body: {
      organizations: [{ id: 'o-1', name: 'Pace Certo', role }],
      active_organization_id: active,
    },
  };
}

function sequence(...bodies: unknown[]) {
  let call = 0;
  return () => {
    const body = bodies[Math.min(call, bodies.length - 1)];
    call += 1;
    return { status: 200, body };
  };
}

function setup(routes: Routes) {
  return installFakeApi({ ...AUTHENTICATED, ...routes });
}

describe('Convites', () => {
  it('Owner convida com papel, vê o pendente e cancela', async () => {
    const api = setup({
      [ORGS]: orgs('owner'),
      [LIST]: sequence(
        { invitations: [] },
        { invitations: [{ ...CONVITE, role: 'coach' }] },
        { invitations: [] },
      ),
      [INVITE]: { status: 201, body: { ...CONVITE, role: 'coach' } },
      'DELETE /v1/identity/invitations/i-1': { status: 204 },
    });
    const { container } = renderRoute('/convites');

    expect(await screen.findByText('Nenhum convite pendente.')).toBeInTheDocument();
    await expectNoAxeViolations(container);

    const user = userEvent.setup();
    await user.type(screen.getByLabelText('E-mail da pessoa'), 'bia@exemplo.com');
    await user.selectOptions(screen.getByLabelText('Papel'), 'Treinador(a)');
    await user.click(screen.getByRole('button', { name: 'Enviar convite' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Convite enviado para bia@exemplo.com. O link vale por 7 dias.',
    );
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({
      email: 'bia@exemplo.com',
      role: 'coach',
    });
    const lista = screen.getByRole('list', { name: 'Convites pendentes' });
    expect(within(lista).getByText(/Treinador\(a\) · vale até/)).toBeInTheDocument();
    await expectNoAxeViolations(container);

    await user.click(screen.getByRole('button', { name: 'Cancelar convite para bia@exemplo.com' }));
    expect(await screen.findByRole('status')).toHaveTextContent('cancelado');
    expect(screen.getByText('Nenhum convite pendente.')).toBeInTheDocument();
  });

  it('Coach só convida atletas, sem escolher papel', async () => {
    const api = setup({
      [ORGS]: orgs('coach'),
      [LIST]: { status: 200, body: { invitations: [] } },
      [INVITE]: { status: 201, body: CONVITE },
    });
    renderRoute('/convites');

    expect(await screen.findByText(/você convida atletas/)).toBeInTheDocument();
    expect(screen.queryByLabelText('Papel')).not.toBeInTheDocument();
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('E-mail da pessoa'), 'bia@exemplo.com');
    await user.click(screen.getByRole('button', { name: 'Enviar convite' }));

    await screen.findByRole('status');
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({
      email: 'bia@exemplo.com',
      role: 'athlete',
    });
  });

  it('Atleta vê que o papel não permite convidar', async () => {
    const api = setup({ [ORGS]: orgs('athlete') });
    renderRoute('/convites');

    expect(await screen.findByText(/seu papel é Atleta/)).toBeInTheDocument();
    expect(api.calls.some((c) => c.path === '/v1/identity/invitations')).toBe(false);
  });

  it('sem organização em uso, aponta para Minhas organizações', async () => {
    setup({ [ORGS]: orgs('owner', null) });
    renderRoute('/convites');

    expect(await screen.findByRole('link', { name: 'Minhas organizações' })).toBeInTheDocument();
  });

  it('valida o e-mail antes de enviar e mostra erros da API', async () => {
    setup({
      [ORGS]: orgs('owner'),
      [LIST]: { status: 200, body: { invitations: [] } },
      [INVITE]: (body) =>
        (body as { email: string }).email === 'x'
          ? { status: 422, body: { detail: 'Informe um e-mail válido.', code: 'invalid_email' } }
          : {
              status: 409,
              body: { detail: 'Esta pessoa já faz parte da organização.', code: 'already_member' },
            },
    });
    renderRoute('/convites');
    const user = userEvent.setup();
    const botao = await screen.findByRole('button', { name: 'Enviar convite' });

    await user.click(botao);
    expect(screen.getByLabelText('E-mail da pessoa')).toHaveAccessibleDescription(
      /Informe o e-mail da pessoa/,
    );

    await user.type(screen.getByLabelText('E-mail da pessoa'), 'x');
    await user.click(botao);
    expect(await screen.findByText('Informe um e-mail válido.')).toBeInTheDocument();

    await user.type(screen.getByLabelText('E-mail da pessoa'), '@exemplo.com');
    await user.click(botao);
    expect(await screen.findByRole('alert')).toHaveTextContent('já faz parte');
  });

  it('mostra erro se não conseguir carregar ou cancelar', async () => {
    setup({ [ORGS]: { status: 500 } });
    renderRoute('/convites');
    expect(await screen.findByText(/Não foi possível falar/)).toBeInTheDocument();
  });

  it('avisa se o cancelamento falhar', async () => {
    setup({
      [ORGS]: orgs('owner'),
      [LIST]: { status: 200, body: { invitations: [CONVITE] } },
      'DELETE /v1/identity/invitations/i-1': {
        status: 404,
        body: { detail: 'Convite não encontrado.', code: 'invitation_not_found' },
      },
    });
    renderRoute('/convites');

    await userEvent
      .setup()
      .click(await screen.findByRole('button', { name: 'Cancelar convite para bia@exemplo.com' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Convite não encontrado.');
  });
});
