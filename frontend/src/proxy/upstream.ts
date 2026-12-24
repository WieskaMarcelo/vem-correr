/**
 * Proxy da borda (ADR-0009): o Cloudflare Pages repassa /v1 para a API no Fly.io.
 *
 * O navegador fala só com a origem do site, então o cookie de sessão continua da
 * mesma origem, sem CORS. A API só aceita pedidos com o segredo compartilhado e lê o
 * IP real de quem chamou no cabeçalho que esta função preenche. Um valor enviado
 * pelo próprio navegador nesses cabeçalhos é sempre substituído.
 */
export interface ProxyEnv {
  API_ORIGIN: string;
  PROXY_SECRET: string;
}

export const SECRET_HEADER = 'x-vem-correr-proxy-secret';
export const CLIENT_IP_HEADER = 'x-vem-correr-client-ip';

export async function buildUpstreamRequest(request: Request, env: ProxyEnv): Promise<Request> {
  const origin = new URL(env.API_ORIGIN);
  if (origin.protocol !== 'https:') throw new Error('API_ORIGIN precisa usar https.');
  if (env.PROXY_SECRET.length < 32) throw new Error('PROXY_SECRET curto demais.');

  const url = new URL(request.url);
  const target = new URL(url.pathname + url.search, origin);
  const headers = new Headers(request.headers);
  headers.delete('host');
  headers.set(SECRET_HEADER, env.PROXY_SECRET);
  const clientIp = request.headers.get('cf-connecting-ip');
  if (clientIp) headers.set(CLIENT_IP_HEADER, clientIp);
  else headers.delete(CLIENT_IP_HEADER);

  const hasBody = request.method !== 'GET' && request.method !== 'HEAD';
  return new Request(target, {
    method: request.method,
    headers,
    body: hasBody ? await request.arrayBuffer() : null,
    redirect: 'manual',
  });
}
