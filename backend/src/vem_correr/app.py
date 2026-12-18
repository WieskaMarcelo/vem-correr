"""Aplicação FastAPI do Vem Correr (monólito modular, ADR-0001).

Executar em desenvolvimento:  uv run uvicorn vem_correr.app:create_app --factory --reload
"""

from fastapi import FastAPI
from sqlalchemy import Engine

from vem_correr import __version__
from vem_correr.db import create_app_engine
from vem_correr.modules.identity.application.ports import BreachedPasswordChecker
from vem_correr.modules.identity.domain.value_objects import LegalDocument
from vem_correr.modules.identity.infrastructure.email import FileOutboxEmailSender
from vem_correr.modules.identity.infrastructure.pwned_passwords import PwnedPasswordsChecker
from vem_correr.modules.identity.infrastructure.system import (
    StaticLegalDocumentCatalog,
    SystemClock,
)
from vem_correr.modules.identity.interface.http import build_identity_router
from vem_correr.modules.identity.interface.organizations_http import build_organizations_router
from vem_correr.modules.identity.wiring import SqlIdentityUseCases
from vem_correr.settings import Settings


def create_app(
    settings: Settings | None = None,
    *,
    engine: Engine | None = None,
    breached_passwords: BreachedPasswordChecker | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = engine or create_app_engine(settings.database_url)

    app = FastAPI(title="Vem Correr API", version=__version__)
    identity = SqlIdentityUseCases(
        engine=engine,
        email_sender=FileOutboxEmailSender(settings.dev_outbox_dir, settings.app_base_url),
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
    app.include_router(build_organizations_router(identity))
    return app
