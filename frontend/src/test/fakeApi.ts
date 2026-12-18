import { vi } from 'vitest';

/**
 * Servidor falso para os testes de tela: cada rota "MÉTODO /caminho" responde com
 * status e corpo definidos no teste. Rotas não previstas falham alto, para que o
 * teste nunca passe por acidente.
 */
export interface FakeResponse {
  status: number;
  body?: unknown;
  headers?: Record<string, string>;
}

export type Routes = Record<string, FakeResponse | ((body: unknown) => FakeResponse)>;

export interface FakeApi {
  calls: { method: string; path: string; body: unknown }[];
}

export function installFakeApi(routes: Routes): FakeApi {
  const api: FakeApi = { calls: [] };
  vi.stubGlobal(
    'fetch',
    vi.fn((input: string, init?: RequestInit) => {
      const method = init?.method ?? 'GET';
      const body: unknown = typeof init?.body === 'string' ? JSON.parse(init.body) : undefined;
      api.calls.push({ method, path: input, body });
      const route = routes[`${method} ${input}`];
      if (!route)
        return Promise.reject(new Error(`Rota não prevista no teste: ${method} ${input}`));
      const response = typeof route === 'function' ? route(body) : route;
      return Promise.resolve(
        new Response(
          response.body === undefined || response.status === 204
            ? null
            : JSON.stringify(response.body),
          { status: response.status, headers: response.headers ?? {} },
        ),
      );
    }),
  );
  return api;
}

export const ANONYMOUS: Routes = {
  'GET /v1/identity/me': {
    status: 401,
    body: { detail: 'Sessão inválida.', code: 'not_authenticated' },
  },
};

export const ANA = { id: 'u-1', name: 'Ana Teste', email: 'ana@exemplo.com' };

export const AUTHENTICATED: Routes = {
  'GET /v1/identity/me': { status: 200, body: ANA },
  'GET /v1/identity/organizations': { status: 200, body: { organizations: [] } },
};
