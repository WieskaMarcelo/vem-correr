import { screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { AUTHENTICATED, installFakeApi, type Routes } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const ORGS = 'GET /v1/identity/organizations';
const EVENTS = 'GET /v1/identity/audit-events';

function orgs(role: string, active: string | null = 'o-1') {
  return {
    status: 200,
    body: {
      organizations: [{ id: 'o-1', name: 'Pace Certo', role }],
      active_organization_id: active,
    },
  };
}

function setup(routes: Routes) {
  return installFakeApi({ ...AUTHENTICATED, ...routes });
}

describe('Auditoria', () => {
  it('Owner vê quem fez o quê e quando, sem IP (RF-15)', async () => {
    setup({
      [ORGS]: orgs('owner'),
      [EVENTS]: {
        status: 200,
        body: {
          events: [
            {
              id: 'e-2',
              action: 'member_removed',
              occurred_at: '2026-12-24T13:05:00+00:00',
              actor_name: 'Ana Teste',
            },
            {
              id: 'e-1',
              action: 'algo_novo',
              occurred_at: '2026-12-23T10:00:00+00:00',
              actor_name: null,
            },
          ],
        },
      },
    });
    const { container } = renderRoute('/auditoria');

    const tabela = await screen.findByRole('table', { name: 'Eventos de Pace Certo' });
    const linhas = within(tabela).getAllByRole('row');
    const primeira = linhas[1] as HTMLElement;
    const segunda = linhas[2] as HTMLElement;
    expect(primeira).toHaveTextContent('Ana Teste');
    expect(primeira).toHaveTextContent('Removeu um membro');
    expect(within(primeira).getByText(/2026/)).toHaveAttribute(
      'datetime',
      '2026-12-24T13:05:00+00:00',
    );
    expect(segunda).toHaveTextContent('Conta excluída ou sistema');
    expect(segunda).toHaveTextContent('Outra ação (algo_novo)');
    await expectNoAxeViolations(container);
  });

  it('mostra aviso quando não há eventos', async () => {
    setup({ [ORGS]: orgs('owner'), [EVENTS]: { status: 200, body: { events: [] } } });
    renderRoute('/auditoria');

    expect(await screen.findByText('Nenhum evento ainda.')).toBeInTheDocument();
  });

  it('Coach não vê a auditoria e a API nem é chamada (RF-10)', async () => {
    const api = setup({ [ORGS]: orgs('coach') });
    renderRoute('/auditoria');

    expect(await screen.findByText(/fica só com a pessoa responsável/)).toBeInTheDocument();
    expect(api.calls.some((c) => c.path.includes('audit-events'))).toBe(false);
  });

  it('sem organização em uso, aponta para Minhas organizações', async () => {
    setup({ [ORGS]: orgs('owner', null) });
    renderRoute('/auditoria');

    expect(await screen.findByRole('link', { name: 'Minhas organizações' })).toBeInTheDocument();
  });

  it('mostra erro genérico quando a API falha', async () => {
    setup({ [ORGS]: orgs('owner'), [EVENTS]: { status: 500, body: {} } });
    renderRoute('/auditoria');

    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });
});
