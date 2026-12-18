/**
 * Cliente HTTP mínimo da API /v1.
 *
 * - Usa caminhos relativos: em desenvolvimento o Vite repassa /v1 para a API, em
 *   produção o mesmo domínio serve as duas coisas. Uma origem só = cookie de sessão
 *   sem CORS.
 * - `credentials: 'same-origin'` envia o cookie HttpOnly; o JavaScript nunca o lê.
 * - Erros da API viram ApiError com o `code` estável que o backend devolve, para a
 *   tela decidir o que mostrar sem depender do texto.
 */

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly retryAfterSeconds: number | null;

  constructor(status: number, code: string, message: string, retryAfterSeconds: number | null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

/** Falha de rede ou resposta inesperada: a tela mostra uma mensagem genérica. */
export const GENERIC_ERROR_MESSAGE =
  'Não foi possível falar com o servidor. Verifique sua conexão e tente de novo.';

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

async function readJson(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

export async function apiRequest(method: Method, path: string, body?: unknown): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      credentials: 'same-origin',
      headers:
        body === undefined
          ? { Accept: 'application/json' }
          : {
              Accept: 'application/json',
              'Content-Type': 'application/json',
            },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
  } catch {
    throw new ApiError(0, 'network_error', GENERIC_ERROR_MESSAGE, null);
  }

  const payload = await readJson(response);
  if (response.ok) return payload;

  const retryAfter = Number(response.headers.get('Retry-After'));
  const detail = isRecord(payload) && typeof payload.detail === 'string' ? payload.detail : null;
  const code = isRecord(payload) && typeof payload.code === 'string' ? payload.code : 'unexpected';
  throw new ApiError(
    response.status,
    code,
    detail ?? GENERIC_ERROR_MESSAGE,
    Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : null,
  );
}
