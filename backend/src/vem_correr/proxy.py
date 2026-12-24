"""Entrada pela borda do Cloudflare (ADR-0009).

No staging, o navegador fala só com o site no Cloudflare Pages, que repassa /v1 para
a API no Fly.io. Assim o cookie de sessão é da mesma origem do site, sem CORS. Para a
API saber o IP real de quem chamou (limite por IP, RNF-03; auditoria, RF-15), o
proxy envia o IP num cabeçalho, junto com um segredo compartilhado.

Regras:
- Com PROXY_SECRET configurado, pedido sem o segredo correto recebe 403 (só /health
  fica aberto, para a checagem do Fly). Ninguém fala com a API sem passar pela borda,
  e ninguém forja o cabeçalho de IP.
- Sem PROXY_SECRET (desenvolvimento e testes), nada muda: o IP é o da conexão.
"""

import hmac
import ipaddress

from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send

SECRET_HEADER = "x-vem-correr-proxy-secret"  # noqa: S105 (nome do cabeçalho, não o segredo)
CLIENT_IP_HEADER = "x-vem-correr-client-ip"
OPEN_PATHS = frozenset({"/health"})


def _valid_ip(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return None


class TrustedProxyMiddleware:
    def __init__(self, app: ASGIApp, *, secret: str) -> None:
        self._app = app
        self._secret = secret.encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in OPEN_PATHS:
            await self._app(scope, receive, send)
            return
        request = Request(scope)
        given = request.headers.get(SECRET_HEADER, "").encode()
        if not hmac.compare_digest(given, self._secret):
            response: Response = JSONResponse(
                {"code": "forbidden", "message": "Acesso permitido só pelo site."},
                status_code=403,
            )
            await response(scope, receive, send)
            return
        client_ip = _valid_ip(request.headers.get(CLIENT_IP_HEADER))
        if client_ip is not None:
            scope.setdefault("state", {})["client_ip"] = client_ip
        await self._app(scope, receive, send)
