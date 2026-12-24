"""Aplicação FastAPI do Vem Correr (monólito modular, ADR-0001).

Executar em desenvolvimento:  uv run uvicorn vem_correr.app:create_app --factory --reload
"""

from fastapi import FastAPI
from sqlalchemy import Engine

from vem_correr import __version__
from vem_correr.db import assert_unprivileged, create_app_engine
from vem_correr.modules.identity.application.ports import BreachedPasswordChecker, EmailSender
from vem_correr.modules.identity.domain.value_objects import LegalDocument
from vem_correr.modules.identity.infrastructure.email import FileOutboxEmailSender
from vem_correr.modules.identity.infrastructure.pwned_passwords import PwnedPasswordsChecker
from vem_correr.modules.identity.infrastructure.resend_email import ResendEmailSender
from vem_correr.modules.identity.infrastructure.system import (
    StaticLegalDocumentCatalog,
    SystemClock,
)
from vem_correr.modules.identity.interface.http import build_identity_router
from vem_correr.modules.identity.wiring import SqlIdentityUseCases
from vem_correr.proxy import TrustedProxyMiddleware
from vem_correr.settings import Settings


def build_email_sender(settings: Settings) -> EmailSender:
    """Arquivo local em desenvolvimento; Resend em staging e produção (ADR-0008)."""
    if settings.email_backend == "resend":
        if not (settings.resend_api_key and settings.email_from):
            raise RuntimeError("EMAIL_BACKEND=resend exige RESEND_API_KEY e EMAIL_FROM.")
        return ResendEmailSender(
            api_key=settings.resend_api_key,
            sender=settings.email_from,
            app_base_url=settings.app_base_url,
        )
    return FileOutboxEmailSender(settings.dev_outbox_dir, settings.app_base_url)


def create_app(
    settings: Settings | None = None,
    *,
    engine: Engine | None = None,
    breached_passwords: BreachedPasswordChecker | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = engine or create_app_engine(settings.database_url, pool_pre_ping=True)
    assert_unprivileged(engine)

    app = FastAPI(title="Vem Correr API", version=__version__)
    identity = SqlIdentityUseCases(
        engine=engine,
        email_sender=build_email_sender(settings),
        breached_passwords=breached_passwords or PwnedPasswordsChecker(),
        legal_documents=StaticLegalDocumentCatalog(
            {
                LegalDocument.TERMS_OF_USE: settings.terms_version,
                LegalDocument.PRIVACY_POLICY: settings.privacy_version,
            }
        ),
        clock=SystemClock(),
    )
    app.include_router(build_identity_router(identity))

    @app.get("/health", include_in_schema=False)
    def health() -> dict[str, str]:
        """Checagem do Fly.io: a aplicação subiu e passou pelo assert_unprivileged."""
        return {"status": "ok"}

    if settings.proxy_secret:
        if len(settings.proxy_secret) < 32:
            raise RuntimeError("PROXY_SECRET precisa ter pelo menos 32 caracteres.")
        app.add_middleware(TrustedProxyMiddleware, secret=settings.proxy_secret)
    return app
