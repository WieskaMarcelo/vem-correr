"""Rotas HTTP do módulo de identidade (RF-01).

A interface não conhece banco, e-mail nem hash: recebe os casos de uso prontos de
uma fábrica (IdentityUseCases), montada fora das camadas, no composition root.
Cada uso é um gerenciador de contexto, que delimita a transação da requisição.
"""

from contextlib import AbstractContextManager
from typing import Protocol

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.ports import LegalDocumentCatalog
from vem_correr.modules.identity.application.register_user import (
    RegisterUser,
    RegisterUserCommand,
)
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.domain.errors import (
    BreachedPasswordError,
    ConsentRequiredError,
    ExpiredVerificationTokenError,
    IdentityError,
    InvalidEmailError,
    InvalidNameError,
    InvalidVerificationTokenError,
    WeakPasswordError,
)
from vem_correr.modules.identity.domain.value_objects import LegalDocument

UNIFORM_MESSAGE = (
    "Se os dados estiverem corretos, enviaremos um link de confirmação para o e-mail informado."
)

# Códigos estáveis para o front-end tratar cada erro sem depender do texto.
_ERROR_CODES: dict[type[IdentityError], tuple[int, str]] = {
    WeakPasswordError: (422, "weak_password"),
    BreachedPasswordError: (422, "breached_password"),
    InvalidEmailError: (422, "invalid_email"),
    InvalidNameError: (422, "invalid_name"),
    ConsentRequiredError: (422, "consent_required"),
    InvalidVerificationTokenError: (400, "invalid_verification_token"),
    ExpiredVerificationTokenError: (400, "expired_verification_token"),
}


class IdentityUseCases(Protocol):
    def register_user(self) -> AbstractContextManager[RegisterUser]: ...
    def confirm_email(self) -> AbstractContextManager[ConfirmEmail]: ...
    def resend_verification(self) -> AbstractContextManager[ResendVerification]: ...
    def legal_documents(self) -> LegalDocumentCatalog: ...


# Limites de tamanho no corpo protegem o servidor de payloads gigantes;
# as regras de negócio (ex.: senha de 10 a 128) continuam no domínio.
class RegistrationRequest(BaseModel):
    name: str = Field(max_length=1000)
    email: str = Field(max_length=1000)
    password: str = Field(max_length=1000)
    accepted_terms_version: str = Field(max_length=64)
    accepted_privacy_version: str = Field(max_length=64)


class EmailVerificationRequest(BaseModel):
    token: str = Field(max_length=512)


class VerificationResendRequest(BaseModel):
    email: str = Field(max_length=1000)


class MessageResponse(BaseModel):
    detail: str


class LegalDocumentsResponse(BaseModel):
    terms_of_use: str
    privacy_policy: str


def _error_response(error: IdentityError) -> JSONResponse:
    status_code, code = _ERROR_CODES.get(type(error), (422, "identity_error"))
    return JSONResponse(status_code=status_code, content={"detail": str(error), "code": code})


def build_identity_router(use_cases: IdentityUseCases) -> APIRouter:
    router = APIRouter(prefix="/v1/identity", tags=["identity"])

    @router.get("/legal-documents", response_model=LegalDocumentsResponse)
    def current_legal_documents() -> LegalDocumentsResponse:
        catalog = use_cases.legal_documents()
        return LegalDocumentsResponse(
            terms_of_use=catalog.current_version(LegalDocument.TERMS_OF_USE),
            privacy_policy=catalog.current_version(LegalDocument.PRIVACY_POLICY),
        )

    @router.post(
        "/registrations",
        status_code=status.HTTP_202_ACCEPTED,
        response_model=MessageResponse,
    )
    def register(body: RegistrationRequest) -> MessageResponse | JSONResponse:
        try:
            with use_cases.register_user() as register_user:
                register_user.execute(RegisterUserCommand(**body.model_dump()))
        except IdentityError as error:
            return _error_response(error)
        return MessageResponse(detail=UNIFORM_MESSAGE)

    @router.post("/email-verifications", response_model=MessageResponse)
    def verify_email(body: EmailVerificationRequest) -> MessageResponse | JSONResponse:
        try:
            with use_cases.confirm_email() as confirm_email:
                confirm_email.execute(body.token)
        except IdentityError as error:
            return _error_response(error)
        return MessageResponse(detail="E-mail confirmado. Sua conta está ativa.")

    @router.post(
        "/verification-resends",
        status_code=status.HTTP_202_ACCEPTED,
        response_model=MessageResponse,
    )
    def resend_verification(body: VerificationResendRequest) -> MessageResponse:
        with use_cases.resend_verification() as resend:
            resend.execute(body.email)
        return MessageResponse(detail=UNIFORM_MESSAGE)

    return router
