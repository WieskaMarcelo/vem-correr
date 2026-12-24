// Cloudflare Pages Function: toda rota /v1/* vai para a API (ADR-0009).
import { buildUpstreamRequest, type ProxyEnv } from '../../src/proxy/upstream';

export async function onRequest(context: { request: Request; env: ProxyEnv }): Promise<Response> {
  return fetch(await buildUpstreamRequest(context.request, context.env));
}
