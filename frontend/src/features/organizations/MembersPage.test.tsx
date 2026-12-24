import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { AUTHENTICATED, installFakeApi, type Routes } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const ORGS = 'GET /v1/identity/organizations';
const MEMBERS = 'GET /v1/identity/members';

const ANA = { id: 'm-1', name: 'Ana Teste', email: 'ana@exemplo.com', role: 'owner', since: 'x' };
const CAIO = {
  id: 'm-2',
  name: 'Caio Coach',
  email: 'caio@exemplo.com',
  role: 'coach',
  since: 'x',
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

describe('Membros', () => {
  it('Owner muda o papel e remove com confirmação (RF-09)', async () => {
    const api = setup({
      [ORGS]: orgs('owner'),
      [MEMBERS]: sequence(
        { members: [ANA, CAIO] },
        { members: [ANA, { ...CAIO, role: 'athlete' }] },
        { members: [ANA] },
      ),
      'PATCH /v1/identity/members/m-2': { status: 200, body: { ...CAIO, role: 'athlete' } },
      'DELETE /v1/identity/members/m-2': { status: 204 },
    });
    const { container } = renderRoute('/membros');

    expect(await screen.findByText('Ana Teste (você)')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Remover Ana/ })).not.toBeInTheDocument();
    await expectNoAxeViolations(container);

    const user = userEvent.setup();
    await user.selectOptions(screen.getByLabelText('Papel de Caio Coach'), 'Atleta');
    expect(await screen.findByRole('status')).toHaveTextContent('Caio Coach agora é Atleta.');
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ role: 'athlete' });

    await user.click(screen.getByRole('button', { name: 'Remover Caio Coach' }));
    expect(api.calls.some((c) => c.method === 'DELETE')).toBe(false);
    await user.click(screen.getByRole('button', { name: 'Confirmar remoção Caio Coach' }));

    expect(await screen.findByRole('status')).toHaveTextContent('Caio Coach foi removido(a)');
    expect(screen.queryByText('Caio Coach')).not.toBeInTheDocument();
  });

  it('mostra o motivo quando a regra do último responsável barra (CA-08)', async () => {
    setup({
      [ORGS]: orgs('owner'),
      [MEMBERS]: { status: 200, body: { members: [ANA] } },
      'PATCH /v1/identity/members/m-1': {
        status: 409,
        body: {
          detail: 'A organização precisa de pelo menos uma pessoa responsável.',
          code: 'last_owner',
        },
      },
    });
    renderRoute('/membros');

    await userEvent
      .setup()
      .selectOptions(await screen.findByLabelText('Papel de Ana Teste'), 'Treinador(a)');
    expect(await screen.findByRole('alert')).toHaveTextContent('pelo menos uma pessoa');
  });

  it('Coach vê os atletas, sem ações', async () => {
    setup({
      [ORGS]: orgs('coach'),
      [MEMBERS]: {
        status: 200,
        body: { members: [{ ...CAIO, id: 'm-3', name: 'Dani', role: 'athlete' }] },
      },
    });
    renderRoute('/membros');

    expect(await screen.findByText('Dani')).toBeInTheDocument();
    expect(screen.getByText('Atleta')).toBeInTheDocument();
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
  });

  it('Coach sem atletas vê a lista vazia', async () => {
    setup({ [ORGS]: orgs('coach'), [MEMBERS]: { status: 200, body: { members: [] } } });
    renderRoute('/membros');
    expect(await screen.findByText('Nenhum atleta ainda.')).toBeInTheDocument();
  });

  it('Atleta não vê a lista', async () => {
    const api = setup({ [ORGS]: orgs('athlete') });
    renderRoute('/membros');
    expect(await screen.findByText(/seu papel é Atleta/)).toBeInTheDocument();
    expect(api.calls.some((c) => c.path === '/v1/identity/members')).toBe(false);
  });

  it('sem organização em uso, aponta para Minhas organizações', async () => {
    setup({ [ORGS]: orgs('owner', null) });
    renderRoute('/membros');
    expect(await screen.findByRole('link', { name: 'Minhas organizações' })).toBeInTheDocument();
  });

  it('mostra erro se não conseguir carregar', async () => {
    setup({ [ORGS]: { status: 500 } });
    renderRoute('/membros');
    expect(await screen.findByText(/Não foi possível falar/)).toBeInTheDocument();
  });
});
