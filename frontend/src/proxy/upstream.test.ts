// @vitest-environment node
import { describe, expect, it } from 'vitest';
import { buildUpstreamRequest, CLIENT_IP_HEADER, SECRET_HEADER } from './upstream';

const ENV = { API_ORIGIN: 'https://api.exemplo.com', PROXY_SECRET: 's'.repeat(40) };

describe('proxy da borda (ADR-0009)', () => {
  it('repassa caminho, consulta, cookie e corpo, com segredo e IP real', async () => {
    const original = new Request('https://site.exemplo.com/v1/identity/sessions?x=1', {
      method: 'POST',
      headers: {
        cookie: 'vc_session=abc',
        'content-type': 'application/json',
        'cf-connecting-ip': '203.0.113.7',
        [SECRET_HEADER]: 'forjado',
      },
      body: JSON.stringify({ email: 'ana@exemplo.com' }),
    });

    const upstream = await buildUpstreamRequest(original, ENV);

    expect(upstream.url).toBe('https://api.exemplo.com/v1/identity/sessions?x=1');
    expect(upstream.method).toBe('POST');
    expect(upstream.redirect).toBe('manual');
    expect(upstream.headers.get('cookie')).toBe('vc_session=abc');
    expect(upstream.headers.get(SECRET_HEADER)).toBe(ENV.PROXY_SECRET);
    expect(upstream.headers.get(CLIENT_IP_HEADER)).toBe('203.0.113.7');
    expect(await upstream.json()).toEqual({ email: 'ana@exemplo.com' });
  });

  it('descarta IP enviado pelo navegador quando a borda não informa o IP', async () => {
    const original = new Request('https://site.exemplo.com/v1/identity/me', {
      headers: { [CLIENT_IP_HEADER]: '10.0.0.1' },
    });

    const upstream = await buildUpstreamRequest(original, ENV);

    expect(upstream.headers.get(CLIENT_IP_HEADER)).toBeNull();
    expect(upstream.body).toBeNull();
  });

  it('recusa configuração insegura', async () => {
    const pedido = () => new Request('https://site.exemplo.com/v1/x');
    await expect(
      buildUpstreamRequest(pedido(), { ...ENV, API_ORIGIN: 'http://api.exemplo.com' }),
    ).rejects.toThrow('https');
    await expect(buildUpstreamRequest(pedido(), { ...ENV, PROXY_SECRET: 'curto' })).rejects.toThrow(
      'PROXY_SECRET',
    );
  });
});
