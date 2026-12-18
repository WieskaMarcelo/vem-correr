import { describe, expect, it } from 'vitest';
import { installFakeApi } from '../../test/fakeApi';
import { organizationsApi } from './api';

const LIST = 'GET /v1/identity/organizations';

describe('organizationsApi', () => {
  it('converte a lista para o formato da tela', async () => {
    installFakeApi({
      [LIST]: {
        status: 200,
        body: {
          organizations: [{ id: 'o-1', name: 'Pace Certo', role: 'owner' }],
          active_organization_id: 'o-1',
        },
      },
    });
    await expect(organizationsApi.listMine()).resolves.toEqual({
      organizations: [{ id: 'o-1', name: 'Pace Certo', role: 'owner' }],
      activeOrganizationId: 'o-1',
    });
  });

  it.each([
    ['corpo vazio', null],
    ['lista ausente', { active_organization_id: null }],
    ['ativa com tipo errado', { organizations: [], active_organization_id: 3 }],
    [
      'item sem nome',
      { organizations: [{ id: 'o-1', role: 'owner' }], active_organization_id: null },
    ],
    ['item nulo', { organizations: [null], active_organization_id: null }],
    [
      'papel desconhecido',
      { organizations: [{ id: 'o-1', name: 'X', role: 'admin' }], active_organization_id: null },
    ],
  ])('recusa resposta inesperada: %s', async (_caso, body) => {
    installFakeApi({ [LIST]: { status: 200, body } });
    await expect(organizationsApi.listMine()).rejects.toMatchObject({ code: 'unexpected' });
  });
});
