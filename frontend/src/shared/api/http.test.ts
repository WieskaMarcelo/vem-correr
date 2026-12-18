import { describe, expect, it, vi } from 'vitest';
import { installFakeApi } from '../../test/fakeApi';
import { ApiError, apiRequest, GENERIC_ERROR_MESSAGE } from './http';

describe('apiRequest', () => {
  it('envia JSON com o cookie da mesma origem e devolve o corpo', async () => {
    const api = installFakeApi({ 'POST /v1/x': { status: 200, body: { ok: true } } });

    await expect(apiRequest('POST', '/v1/x', { a: 1 })).resolves.toEqual({ ok: true });

    expect(api.calls).toEqual([{ method: 'POST', path: '/v1/x', body: { a: 1 } }]);
    const init = vi.mocked(fetch).mock.calls[0]?.[1];
    expect(init?.credentials).toBe('same-origin');
    expect(init?.headers).toMatchObject({ 'Content-Type': 'application/json' });
  });

  it('devolve null quando a resposta não tem corpo (204)', async () => {
    installFakeApi({ 'DELETE /v1/x': { status: 204 } });
    await expect(apiRequest('DELETE', '/v1/x')).resolves.toBeNull();
  });

  it('transforma erro da API em ApiError com código e Retry-After', async () => {
    installFakeApi({
      'POST /v1/x': {
        status: 429,
        body: { detail: 'Muitas tentativas.', code: 'too_many_login_attempts' },
        headers: { 'Retry-After': '60' },
      },
    });

    const error = await apiRequest('POST', '/v1/x', {}).catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 429,
      code: 'too_many_login_attempts',
      message: 'Muitas tentativas.',
      retryAfterSeconds: 60,
    });
  });

  it('usa mensagem genérica quando o erro não segue o formato da API', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(new Response('<html>', { status: 502 }))),
    );

    await expect(apiRequest('GET', '/v1/x')).rejects.toMatchObject({
      status: 502,
      code: 'unexpected',
      message: GENERIC_ERROR_MESSAGE,
      retryAfterSeconds: null,
    });
  });

  it('trata falha de rede como erro genérico, sem detalhes técnicos na tela', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))),
    );

    await expect(apiRequest('GET', '/v1/x')).rejects.toMatchObject({
      status: 0,
      code: 'network_error',
      message: GENERIC_ERROR_MESSAGE,
    });
  });
});
