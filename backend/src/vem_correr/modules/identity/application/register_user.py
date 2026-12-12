"""Caso de uso: cadastrar usuário (RF-01, RF-12, RNF-01, RNF-02; CA-01, CA-02)."""

from dataclasses import dataclass

from vem_correr.modules.identity.application.ports import (
    BreachedPasswordChecker,
    Clock,
    EmailSender,
    LegalDocumentCatalog,
    PasswordHasher,
    TokenService,
    UserRepository,
)
from vem_correr.modules.identity.domain.errors import (
    BreachedPasswordError,
    ConsentRequiredError,
    EmailAlreadyRegisteredError,
)
from vem_correr.modules.identity.domain.password_policy import validate_password
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import (
    Consent,
    EmailAddress,
    LegalDocument,
    PersonName,
)


@dataclass(frozen=True, slots=True)
class RegisterUserCommand:
    name: str
    email: str
    password: str
    accepted_terms_version: str
    accepted_privacy_version: str


class RegisterUser:
    def __init__(
        self,
        *,
        users: UserRepository,
        password_hasher: PasswordHasher,
        breached_passwords: BreachedPasswordChecker,
        tokens: TokenService,
        email_sender: EmailSender,
        clock: Clock,
        legal_documents: LegalDocumentCatalog,
    ) -> None:
        self._users = users
        self._hasher = password_hasher
        self._breached = breached_passwords
        self._tokens = tokens
        self._email = email_sender
        self._clock = clock
        self._legal = legal_documents

    def execute(self, command: RegisterUserCommand) -> None:
        """Cadastra o usuário. Não retorna nada de propósito.

        O resultado é o mesmo exista ou não uma conta com o e-mail informado, para
        não revelar quem tem conta (mesmo princípio do RF-03).
        """
        name = PersonName.parse(command.name)
        email = EmailAddress.parse(command.email)
        validate_password(command.password)
        self._ensure_current_consents(command)
        if self._breached.is_breached(command.password):
            raise BreachedPasswordError()

        # O hash é calculado sempre, mesmo se o e-mail já existir, para que o tempo
        # de resposta não denuncie a existência da conta.
        password_hash = self._hasher.hash(command.password)

        if self._users.get_by_email(email) is not None:
            return

        now = self._clock.now()
        raw_token = self._tokens.generate()
        user = User.register(
            name=name,
            email=email,
            password_hash=password_hash,
            verification_token_hash=self._tokens.hash(raw_token),
            consents=[
                Consent(LegalDocument.TERMS_OF_USE, command.accepted_terms_version, now),
                Consent(LegalDocument.PRIVACY_POLICY, command.accepted_privacy_version, now),
            ],
            now=now,
        )
        try:
            self._users.add(user)
        except EmailAlreadyRegisteredError:
            # Outro cadastro com o mesmo e-mail venceu a corrida: mesmo resultado silencioso.
            return
        self._email.send_verification(to=email, name=name.value, raw_token=raw_token)

    def _ensure_current_consents(self, command: RegisterUserCommand) -> None:
        accepted = {
            LegalDocument.TERMS_OF_USE: command.accepted_terms_version,
            LegalDocument.PRIVACY_POLICY: command.accepted_privacy_version,
        }
        for document, version in accepted.items():
            if version != self._legal.current_version(document):
                raise ConsentRequiredError()
