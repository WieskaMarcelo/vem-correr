import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoAxeViolations } from '../../test/axe';
import { ANONYMOUS, AUTHENTICATED, installFakeApi, type Routes } from '../../test/fakeApi';
import { renderRoute } from '../../test/renderRoute';

const LIST = 'GET /v1/identity/organizations';
const CREATE = 'POST /v1/identity/organizations';
const SWITCH = 'PUT /v1/identity/sessions/current/active-organization';

const PACE = { id: 'o-1', name: 'Pace Certo', role: 'owner' };
const CLUBE = { id: 'o-2', name: 'Clube Y', role: 'coach' };

function withList(
  ...states: { organizations: unknown[]; active_organization_id: string | null }[]
) {
  let call = 0;
  return () => {
    const body = states[Math.min(call, states.length - 1)];
    call += 1;
    return { status: 200, body };
  };
}

function setup(routes: Routes) {
  return installFakeApi({ ...AUTHENTICATED, ...routes });
}

describe('Minhas organizações', () => {
  it('sem sessão, manda para o login', async () => {
    installFakeApi(ANONYMOUS);
    const { router } = renderRoute('/organizacoes');

    expect(await screen.findByRole('heading', { name: 'Entrar' })).toBeInTheDocument();
    expect(router.state.location.state).toEqual({ from: '/organizacoes' });
  });

  it('sem organizações, convida a criar a primeira e a cria (CA-07)', async () => {
    const api = setup({
      [LIST]: withList(
        { organizations: [], active_organization_id: null },
        { organizations: [PACE], active_organization_id: 'o-1' },
      ),
      [CREATE]: { status: 201, body: PACE },
    });
    const { container } = renderRoute('/organizacoes');

    expect(await screen.findByText(/ainda não faz parte/)).toBeInTheDocument();
    await expectNoAxeViolations(container);

    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Nome da organização'), 'Pace Certo');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Pace Certo foi criada. Você é a pessoa responsável por ela.',
    );
    const item = within(screen.getByRole('list', { name: 'Organizações' })).getByRole('listitem');
    expect(item).toHaveTextContent('Pace Certo');
    expect(item).toHaveTextContent('Responsável');
    expect(item).toHaveTextContent('Em uso');
    expect(within(item).getByRole('link', { name: 'Convidar pessoas' })).toHaveAttribute(
      'href',
      '/convites',
    );
    expect(within(item).getByRole('link', { name: 'Ver auditoria' })).toHaveAttribute(
      'href',
      '/auditoria',
    );
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Pace Certo' });
    expect(screen.getByLabelText('Nome da organização')).toHaveValue('');
  });

  it('valida o nome antes de enviar', async () => {
    const api = setup({ [LIST]: withList({ organizations: [], active_organization_id: null }) });
    renderRoute('/organizacoes');

    await userEvent.setup().click(await screen.findByRole('button', { name: 'Criar organização' }));

    expect(screen.getByLabelText('Nome da organização')).toHaveAccessibleDescription(
      /Informe um nome com pelo menos 2 caracteres/,
    );
    expect(api.calls.some((c) => c.method === 'POST')).toBe(false);
  });

  it('mostra no campo o erro de nome vindo da API', async () => {
    setup({
      [LIST]: withList({ organizations: [], active_organization_id: null }),
      [CREATE]: {
        status: 422,
        body: {
          detail: 'Informe um nome de organização com 2 a 120 caracteres.',
          code: 'invalid_organization_name',
        },
      },
    });
    renderRoute('/organizacoes');
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText('Nome da organização'), 'ab');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByText(/com 2 a 120 caracteres/)).toBeInTheDocument();
    expect(screen.getByLabelText('Nome da organização')).toHaveAttribute('aria-invalid', 'true');
  });

  it('troca a organização em uso sem novo login (CA-12)', async () => {
    const api = setup({
      [LIST]: withList(
        { organizations: [CLUBE, PACE], active_organization_id: 'o-1' },
        { organizations: [CLUBE, PACE], active_organization_id: 'o-2' },
      ),
      [SWITCH]: { status: 200, body: CLUBE },
    });
    const { container } = renderRoute('/organizacoes');

    const botao = await screen.findByRole('button', { name: 'Usar Clube Y' });
    expect(screen.getByText('Treinador(a)')).toBeInTheDocument();
    await expectNoAxeViolations(container);

    await userEvent.setup().click(botao);

    expect(await screen.findByRole('status')).toHaveTextContent('Agora você está usando Clube Y.');
    expect(screen.getByRole('button', { name: 'Usar Pace Certo' })).toBeInTheDocument();
    expect(api.calls.find((c) => c.method === 'PUT')?.body).toEqual({ organization_id: 'o-2' });
  });

  it('avisa quando a organização não está mais disponível (RF-11)', async () => {
    setup({
      [LIST]: withList({ organizations: [CLUBE, PACE], active_organization_id: 'o-1' }),
      [SWITCH]: {
        status: 404,
        body: { detail: 'Organização não encontrada.', code: 'organization_not_found' },
      },
    });
    renderRoute('/organizacoes');

    await userEvent.setup().click(await screen.findByRole('button', { name: 'Usar Clube Y' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Organização não encontrada.');
  });

  it('mostra erro se não conseguir carregar a lista', async () => {
    setup({ [LIST]: { status: 500 } });
    renderRoute('/organizacoes');

    expect(await screen.findByText(/Não foi possível falar/)).toBeInTheDocument();
  });

  it('mostra erro genérico se a criação falhar no servidor', async () => {
    setup({
      [LIST]: withList({ organizations: [], active_organization_id: null }),
      [CREATE]: { status: 500 },
    });
    renderRoute('/organizacoes');
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText('Nome da organização'), 'Pace Certo');
    await user.click(screen.getByRole('button', { name: 'Criar organização' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Não foi possível falar/);
  });

  it('sair da organização pede confirmação', async () => {
    const api = setup({
      [LIST]: withList(
        { organizations: [PACE], active_organization_id: 'o-1' },
        { organizations: [], active_organization_id: null },
      ),
      'DELETE /v1/identity/members/me': { status: 204 },
    });
    renderRoute('/organizacoes');
    const user = userEvent.setup();

    await user.click(await screen.findByRole('button', { name: 'Sair de Pace Certo' }));
    expect(api.calls.some((c) => c.method === 'DELETE')).toBe(false);
    await user.click(screen.getByRole('button', { name: 'Confirmar saída de Pace Certo' }));

    expect(await screen.findByRole('status')).toHaveTextContent('Você saiu de Pace Certo.');
    expect(screen.getByText(/ainda não faz parte/)).toBeInTheDocument();
  });

  it('mostra quando o único responsável tenta sair (CA-08)', async () => {
    setup({
      [LIST]: withList({ organizations: [PACE], active_organization_id: 'o-1' }),
      'DELETE /v1/identity/members/me': {
        status: 409,
        body: {
          detail: 'A organização precisa de pelo menos uma pessoa responsável.',
          code: 'last_owner',
        },
      },
    });
    renderRoute('/organizacoes');
    const user = userEvent.setup();
    await user.click(await screen.findByRole('button', { name: 'Sair de Pace Certo' }));
    await user.click(screen.getByRole('button', { name: 'Confirmar saída de Pace Certo' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('pelo menos uma pessoa');
  });
});
