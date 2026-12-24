"""Rotas HTTP do módulo de identidade (RF-01, RF-02, RF-03, RF-06, RF-07).

A interface não conhece banco, e-mail nem hash: recebe os casos de uso prontos de
uma fábrica (IdentityUseCases), montada fora das camadas, no composition root.
Cada uso é um gerenciador de contexto, que delimita a transação da requisição.
"""

from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter, Cookie, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from vem_correr.modules.identity.application.audit_trail import ListAuditEvents
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.invitations import (
    AcceptInvitation,
    CancelInvitation,
    InviteMember,
    ListInvitations,
)
from vem_correr.modules.identity.application.members import (
    ChangeMemberRole,
    LeaveOrganization,
    ListMembers,
    RemoveMember,
)
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
    SwitchActiveOrganization,
)
from vem_correr.modules.identity.application.password_reset import (
    RequestPasswordReset,
    ResetPassword,
)
from vem_correr.modules.identity.application.ports import LegalDocumentCatalog
from vem_correr.modules.identity.application.rate_limit import (
    RateLimitBucket,
    ThrottleRequests,
)
from vem_correr.modules.identity.application.register_user import (
    RegisterUser,
    RegisterUserCommand,
)
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.application.sessions import (
    Authenticate,
    Authenticated,
    Login,
    Logout,
)
from vem_correr.modules.identity.domain.audit import AuditEntry
from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    AlreadyMemberError,
    BreachedPasswordError,
    ConsentRequiredError,
    EmailNotVerifiedError,
    ExpiredInvitationError,
    ExpiredPasswordResetTokenError,
    ExpiredVerificationTokenError,
    IdentityError,
    InvalidCredentialsError,
    InvalidEmailError,
    InvalidInvitationTokenError,
    InvalidNameError,
    InvalidOrganizationNameError,
    InvalidPasswordResetTokenError,
    InvalidVerificationTokenError,
    InvitationNotFoundError,
    LastOwnerError,
    MemberNotFoundError,
    NoActiveOrganizationError,
    NotAuthenticatedError,
    OrganizationNotFoundError,
    TooManyLoginAttemptsError,
    TooManyRequestsError,
    WeakPasswordError,
)
from vem_correr.modules.identity.domain.invitation import Invitation
from vem_correr.modules.identity.domain.organization import Member, MyOrganization, Role
from vem_correr.modules.identity.domain.session import SESSION_IDLE_TIMEOUT
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import LegalDocument

SESSION_COOKIE = "vc_session"

UNIFORM_MESSAGE = (
    "Se os dados estiverem corretos, enviaremos um link de confirmação para o e-mail informado."
)

# CA-03: a mesma resposta exista ou não uma conta com o e-mail.
RESET_LINK_MESSAGE = (
    "Se existir uma conta com este e-mail, enviaremos um link para criar uma nova senha. "
    "O link vale por 1 hora."
)

# Códigos estáveis para o front-end tratar cada erro sem depender do texto.
_ERROR_CODES: dict[type[IdentityError], tuple[int, str]] = {
    WeakPasswordError: (422, "weak_password"),
    BreachedPasswordError: (422, "breached_password"),
    InvalidEmailError: (422, "invalid_email"),
    InvalidNameError: (422, "invalid_name"),
    ConsentRequiredError: (422, "consent_required"),
    InvalidOrganizationNameError: (422, "invalid_organization_name"),
    InvalidVerificationTokenError: (400, "invalid_verification_token"),
    ExpiredVerificationTokenError: (400, "expired_verification_token"),
    InvalidPasswordResetTokenError: (400, "invalid_password_reset_token"),
    ExpiredPasswordResetTokenError: (400, "expired_password_reset_token"),
    InvalidCredentialsError: (401, "invalid_credentials"),
    NotAuthenticatedError: (401, "not_authenticated"),
    EmailNotVerifiedError: (403, "email_not_verified"),
    OrganizationNotFoundError: (404, "organization_not_found"),
    InvitationNotFoundError: (404, "invitation_not_found"),
    ActionNotAllowedError: (403, "forbidden"),
    NoActiveOrganizationError: (409, "no_active_organization"),
    AlreadyMemberError: (409, "already_member"),
    InvalidInvitationTokenError: (400, "invalid_invitation"),
    ExpiredInvitationError: (400, "expired_invitation"),
    MemberNotFoundError: (404, "member_not_found"),
    LastOwnerError: (409, "last_owner"),
    TooManyLoginAttemptsError: (429, "too_many_login_attempts"),
    TooManyRequestsError: (429, "too_many_requests"),
}


class IdentityUseCases(Protocol):
    def register_user(self) -> AbstractContextManager[RegisterUser]: ...
    def confirm_email(self) -> AbstractContextManager[ConfirmEmail]: ...
    def resend_verification(self) -> AbstractContextManager[ResendVerification]: ...
    def legal_documents(self) -> LegalDocumentCatalog: ...
    def login(self) -> AbstractContextManager[Login]: ...
    def authenticate(self) -> AbstractContextManager[Authenticate]: ...
    def logout(self) -> AbstractContextManager[Logout]: ...
    def request_password_reset(self) -> AbstractContextManager[RequestPasswordReset]: ...
    def reset_password(self) -> AbstractContextManager[ResetPassword]: ...
    def throttle(self) -> AbstractContextManager[ThrottleRequests]: ...
    # Os casos de uso de organização recebem quem está logado, porque a transação
    # abre o contexto do banco (RLS) em nome dessa pessoa (ADR-0006).
    def create_organization(self, user_id: UUID) -> AbstractContextManager[CreateOrganization]: ...
    def list_my_organizations(
        self, user_id: UUID
    ) -> AbstractContextManager[ListMyOrganizations]: ...
    def switch_active_organization(
        self, user_id: UUID
    ) -> AbstractContextManager[SwitchActiveOrganization]: ...
    def invite_member(self, user: User) -> AbstractContextManager[InviteMember]: ...
    def list_invitations(self, user: User) -> AbstractContextManager[ListInvitations]: ...
    def cancel_invitation(self, user: User) -> AbstractContextManager[CancelInvitation]: ...
    def accept_invitation(self, user: User) -> AbstractContextManager[AcceptInvitation]: ...
    def list_members(self, user_id: UUID) -> AbstractContextManager[ListMembers]: ...
    def list_audit_events(self, user_id: UUID) -> AbstractContextManager[ListAuditEvents]: ...
    def change_member_role(self, user_id: UUID) -> AbstractContextManager[ChangeMemberRole]: ...
    def remove_member(self, user_id: UUID) -> AbstractContextManager[RemoveMember]: ...
    def leave_organization(self, user_id: UUID) -> AbstractContextManager[LeaveOrganization]: ...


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


class LoginRequest(BaseModel):
    email: str = Field(max_length=1000)
    password: str = Field(max_length=1000)


class PasswordResetRequest(BaseModel):
    email: str = Field(max_length=1000)


class PasswordResetConfirmation(BaseModel):
    token: str = Field(max_length=512)
    password: str = Field(max_length=1000)


class UserResponse(BaseModel):
    id: str
    name: str
    email: str

    @classmethod
    def from_user(cls, user: User) -> "UserResponse":
        return cls(id=str(user.id), name=user.name.value, email=user.email.value)


class LoginResponse(BaseModel):
    user: UserResponse


class MessageResponse(BaseModel):
    detail: str


class OrganizationCreation(BaseModel):
    name: str = Field(max_length=1000)


class ActiveOrganizationChange(BaseModel):
    organization_id: UUID


class OrganizationResponse(BaseModel):
    id: str
    name: str
    role: str

    @classmethod
    def from_mine(cls, mine: MyOrganization) -> "OrganizationResponse":
        return cls(
            id=str(mine.organization.id),
            name=mine.organization.name.value,
            role=mine.role.value,
        )


class MyOrganizationsResponse(BaseModel):
    organizations: list[OrganizationResponse]
    active_organization_id: str | None


class InvitationRequest(BaseModel):
    email: str = Field(max_length=1000)
    role: Role


class InvitationAcceptance(BaseModel):
    token: str = Field(max_length=512)


class InvitationResponse(BaseModel):
    id: str
    email: str
    role: str
    expires_at: str

    @classmethod
    def from_invitation(cls, invitation: Invitation) -> "InvitationResponse":
        return cls(
            id=str(invitation.id),
            email=invitation.email.value,
            role=invitation.role.value,
            expires_at=invitation.expires_at.isoformat(),
        )


class InvitationsResponse(BaseModel):
    invitations: list[InvitationResponse]


class RoleChange(BaseModel):
    role: Role


class MemberResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    since: str

    @classmethod
    def from_member(cls, member: Member) -> "MemberResponse":
        return cls(
            id=str(member.membership_id),
            name=member.name.value,
            email=member.email.value,
            role=member.role.value,
            since=member.since.isoformat(),
        )


class MembersResponse(BaseModel):
    members: list[MemberResponse]


class AuditEventResponse(BaseModel):
    id: str
    action: str
    occurred_at: str
    actor_name: str | None

    @classmethod
    def from_entry(cls, entry: AuditEntry) -> "AuditEventResponse":
        return cls(
            id=str(entry.id),
            action=entry.action.value,
            occurred_at=entry.occurred_at.isoformat(),
            actor_name=entry.actor_name,
        )


class AuditEventsResponse(BaseModel):
    events: list[AuditEventResponse]


class LegalDocumentsResponse(BaseModel):
    terms_of_use: str
    privacy_policy: str


def _error_response(error: IdentityError) -> JSONResponse:
    status_code, code = _ERROR_CODES.get(type(error), (422, "identity_error"))
    response = JSONResponse(status_code=status_code, content={"detail": str(error), "code": code})
    if isinstance(error, TooManyLoginAttemptsError | TooManyRequestsError):
        response.headers["Retry-After"] = str(error.retry_after_seconds)
    return response


def _set_session_cookie(response: Response, raw_token: str) -> None:
    # RNF-02: HttpOnly (JavaScript não lê), Secure (só HTTPS) e SameSite (dificulta CSRF).
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=int(SESSION_IDLE_TIMEOUT.total_seconds()),
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )


def _client_ip(request: Request) -> str | None:
    # Atrás da borda do Cloudflare, o IP real vem do proxy confiável (ADR-0009).
    forwarded = getattr(request.state, "client_ip", None)
    if isinstance(forwarded, str):
        return forwarded
    return request.client.host if request.client else None


def build_identity_router(use_cases: IdentityUseCases) -> APIRouter:
    router = APIRouter(prefix="/v1/identity", tags=["identity"])

    def throttle(bucket: RateLimitBucket, request: Request) -> None:
        """RNF-03: limite por IP; levanta TooManyRequestsError ao passar do limite."""
        with use_cases.throttle() as throttle_requests:
            throttle_requests.execute(bucket, _client_ip(request))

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
    def register(body: RegistrationRequest, request: Request) -> MessageResponse | JSONResponse:
        try:
            throttle(RateLimitBucket.ACCOUNT_EMAILS, request)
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
    def resend_verification(
        body: VerificationResendRequest, request: Request
    ) -> MessageResponse | JSONResponse:
        try:
            throttle(RateLimitBucket.ACCOUNT_EMAILS, request)
        except IdentityError as error:
            return _error_response(error)
        with use_cases.resend_verification() as resend:
            resend.execute(body.email)
        return MessageResponse(detail=UNIFORM_MESSAGE)

    @router.post("/sessions", response_model=LoginResponse)
    def login(
        body: LoginRequest, request: Request, response: Response
    ) -> LoginResponse | JSONResponse:
        try:
            throttle(RateLimitBucket.LOGIN, request)
            with use_cases.login() as login_use_case:
                result = login_use_case.execute(body.email, body.password, ip=_client_ip(request))
        except IdentityError as error:
            return _error_response(error)
        _set_session_cookie(response, result.raw_session_token)
        return LoginResponse(user=UserResponse.from_user(result.user))

    @router.delete("/sessions/current", status_code=status.HTTP_204_NO_CONTENT)
    def logout(
        response: Response, vc_session: str | None = Cookie(default=None, max_length=512)
    ) -> None:
        if vc_session:
            with use_cases.logout() as logout_use_case:
                logout_use_case.execute(vc_session)
        response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True)

    @router.post(
        "/password-resets",
        status_code=status.HTTP_202_ACCEPTED,
        response_model=MessageResponse,
    )
    def request_password_reset(
        body: PasswordResetRequest, request: Request
    ) -> MessageResponse | JSONResponse:
        try:
            throttle(RateLimitBucket.ACCOUNT_EMAILS, request)
        except IdentityError as error:
            return _error_response(error)
        with use_cases.request_password_reset() as request_reset:
            request_reset.execute(body.email, ip=_client_ip(request))
        return MessageResponse(detail=RESET_LINK_MESSAGE)

    @router.post("/password-reset-confirmations", response_model=MessageResponse)
    def reset_password(
        body: PasswordResetConfirmation, request: Request
    ) -> MessageResponse | JSONResponse:
        try:
            with use_cases.reset_password() as reset:
                reset.execute(body.token, body.password, ip=_client_ip(request))
        except IdentityError as error:
            return _error_response(error)
        return MessageResponse(
            detail=(
                "Senha alterada. Por segurança, encerramos todas as sessões. "
                "Entre com a nova senha."
            )
        )

    def authenticated(vc_session: str | None) -> Authenticated:
        """Resolve o cookie em pessoa e sessão; levanta NotAuthenticatedError se não der."""
        if not vc_session:
            raise NotAuthenticatedError()
        with use_cases.authenticate() as authenticate:
            return authenticate.execute(vc_session)

    @router.get("/me", response_model=UserResponse)
    def me(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> UserResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
        except IdentityError as error:
            return _error_response(error)
        return UserResponse.from_user(current.user)

    @router.get("/organizations", response_model=MyOrganizationsResponse)
    def list_organizations(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> MyOrganizationsResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.list_my_organizations(current.user.id) as list_mine:
                mine = list_mine.execute(user_id=current.user.id, session=current.session)
        except IdentityError as error:
            return _error_response(error)
        active = mine.active_organization_id
        return MyOrganizationsResponse(
            organizations=[OrganizationResponse.from_mine(o) for o in mine.organizations],
            active_organization_id=str(active) if active else None,
        )

    @router.post(
        "/organizations",
        status_code=status.HTTP_201_CREATED,
        response_model=OrganizationResponse,
    )
    def create_organization(
        body: OrganizationCreation,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> OrganizationResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.create_organization(current.user.id) as create:
                created = create.execute(
                    user_id=current.user.id,
                    session=current.session,
                    name=body.name,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return OrganizationResponse.from_mine(created)

    @router.put("/sessions/current/active-organization", response_model=OrganizationResponse)
    def switch_active_organization(
        body: ActiveOrganizationChange,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> OrganizationResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.switch_active_organization(current.user.id) as switch:
                active = switch.execute(
                    user_id=current.user.id,
                    session=current.session,
                    organization_id=body.organization_id,
                )
        except IdentityError as error:
            return _error_response(error)
        return OrganizationResponse.from_mine(active)

    @router.get("/invitations", response_model=InvitationsResponse)
    def list_invitations(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> InvitationsResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.list_invitations(current.user) as list_pending:
                pending = list_pending.execute(user_id=current.user.id, session=current.session)
        except IdentityError as error:
            return _error_response(error)
        return InvitationsResponse(
            invitations=[InvitationResponse.from_invitation(i) for i in pending]
        )

    @router.post(
        "/invitations", status_code=status.HTTP_201_CREATED, response_model=InvitationResponse
    )
    def invite(
        body: InvitationRequest,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> InvitationResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.invite_member(current.user) as invite_member:
                invitation = invite_member.execute(
                    actor=current.user,
                    session=current.session,
                    email=body.email,
                    role=body.role,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return InvitationResponse.from_invitation(invitation)

    @router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
    def cancel_invitation(
        invitation_id: UUID,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> Response:
        try:
            current = authenticated(vc_session)
            with use_cases.cancel_invitation(current.user) as cancel:
                cancel.execute(
                    user_id=current.user.id,
                    session=current.session,
                    invitation_id=invitation_id,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.post("/invitation-acceptances", response_model=OrganizationResponse)
    def accept_invitation(
        body: InvitationAcceptance,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> OrganizationResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.accept_invitation(current.user) as accept:
                joined = accept.execute(
                    user=current.user,
                    session=current.session,
                    raw_token=body.token,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return OrganizationResponse.from_mine(joined)

    @router.get("/members", response_model=MembersResponse)
    def list_members(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> MembersResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.list_members(current.user.id) as list_all:
                members = list_all.execute(user_id=current.user.id, session=current.session)
        except IdentityError as error:
            return _error_response(error)
        return MembersResponse(members=[MemberResponse.from_member(m) for m in members])

    @router.get("/audit-events", response_model=AuditEventsResponse)
    def list_audit_events(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> AuditEventsResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.list_audit_events(current.user.id) as list_recent:
                entries = list_recent.execute(user_id=current.user.id, session=current.session)
        except IdentityError as error:
            return _error_response(error)
        return AuditEventsResponse(events=[AuditEventResponse.from_entry(e) for e in entries])

    # Declarada antes de /members/{membership_id}: "me" não é um id.
    @router.delete("/members/me", status_code=status.HTTP_204_NO_CONTENT)
    def leave_organization(
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> Response:
        try:
            current = authenticated(vc_session)
            with use_cases.leave_organization(current.user.id) as leave:
                leave.execute(
                    user_id=current.user.id, session=current.session, ip=_client_ip(request)
                )
        except IdentityError as error:
            return _error_response(error)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.patch("/members/{membership_id}", response_model=MemberResponse)
    def change_member_role(
        membership_id: UUID,
        body: RoleChange,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> MemberResponse | JSONResponse:
        try:
            current = authenticated(vc_session)
            with use_cases.change_member_role(current.user.id) as change:
                member = change.execute(
                    user_id=current.user.id,
                    session=current.session,
                    membership_id=membership_id,
                    role=body.role,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return MemberResponse.from_member(member)

    @router.delete("/members/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_member(
        membership_id: UUID,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> Response:
        try:
            current = authenticated(vc_session)
            with use_cases.remove_member(current.user.id) as remove:
                remove.execute(
                    user_id=current.user.id,
                    session=current.session,
                    membership_id=membership_id,
                    ip=_client_ip(request),
                )
        except IdentityError as error:
            return _error_response(error)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
