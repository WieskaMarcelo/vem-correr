import { describe, expect, it } from 'vitest';
import { ANA, installFakeApi } from '../../test/fakeApi';
import { identityApi } from './api';

describe('identityApi', () => {
  it('currentUser devolve null quando não há sessão (401)', async () => {
    installFakeApi({
      'GET /v1/identity/me': { status: 401, body: { detail: 'x', code: 'not_authenticated' } },
    });
    await expect(identityApi.currentUser()).resolves.toBeNull();
  });

  it('currentUser propaga outros erros', async () => {
    installFakeApi({ 'GET /v1/identity/me': { status: 500, body: {} } });
    await expect(identityApi.currentUser()).rejects.toMatchObject({ status: 500 });
  });

  it('login devolve o usuário da resposta', async () => {
    installFakeApi({ 'POST /v1/identity/sessions': { status: 200, body: { user: ANA } } });
    await expect(identityApi.login('ana@exemplo.com', 'senha')).resolves.toEqual(ANA);
  });

  it('recusa resposta com formato inesperado', async () => {
    installFakeApi({
      'POST /v1/identity/sessions': { status: 200, body: { user: { id: 1 } } },
      'POST /v1/identity/registrations': { status: 202, body: {} },
      'GET /v1/identity/legal-documents': { status: 200, body: { terms_of_use: 1 } },
    });
    await expect(identityApi.login('a', 'b')).rejects.toMatchObject({ code: 'unexpected' });
    await expect(
      identityApi.register({
        name: 'a',
        email: 'b',
        password: 'c',
        accepted_terms_version: 'v',
        accepted_privacy_version: 'v',
      }),
    ).rejects.toMatchObject({ code: 'unexpected' });
    await expect(identityApi.legalDocuments()).rejects.toMatchObject({ code: 'unexpected' });
  });

  it('organizações: valida o formato da resposta', async () => {
    installFakeApi({
      'GET /v1/identity/organizations': { status: 200, body: { organizations: [{ id: 'o' }] } },
      'POST /v1/identity/organizations': {
        status: 201,
        body: { id: 'o', name: 'X', role: 'admin' },
      },
    });
    await expect(identityApi.myOrganizations()).rejects.toMatchObject({ code: 'unexpected' });
    await expect(identityApi.createOrganization('X')).rejects.toMatchObject({
      code: 'unexpected',
    });
  });

  it('organizações: recusa lista ausente', async () => {
    installFakeApi({ 'GET /v1/identity/organizations': { status: 200, body: {} } });
    await expect(identityApi.myOrganizations()).rejects.toMatchObject({ code: 'unexpected' });
  });
});
