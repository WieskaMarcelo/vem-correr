"""Caso de uso RegisterUser (RF-01, RF-12, RNF-01, RNF-02, CA-01, CA-02)."""

import pytest

from tests.identity.fakes import (
    FakeBreachedPasswordChecker,
    FakeEmailSender,
    FakeLegalDocuments,
    FakePasswordHasher,
    FakeTokenService,
    FixedClock,
    InMemoryUserRepository,
)
from vem_correr.modules.identity.application.register_user import (
    RegisterUser,
    RegisterUserCommand,
)
from vem_correr.modules.identity.domain.errors import (
    BreachedPasswordError,
    ConsentRequiredError,
    EmailAlreadyRegisteredError,
    WeakPasswordError,
)
from vem_correr.modules.identity.domain.user import UserStatus
from vem_correr.modules.identity.domain.value_objects import EmailAddress, LegalDocument

SENHA_BOA = "corrida-longa-42"
SENHA_VAZADA = "1234567890"


class Ambiente:
    def __init__(self) -> None:
        self.users = InMemoryUserRepository()
        self.hasher = FakePasswordHasher()
        self.breached = FakeBreachedPasswordChecker({SENHA_VAZADA})
        self.tokens = FakeTokenService()
        self.email = FakeEmailSender()
        self.clock = FixedClock()
        self.legal = FakeLegalDocuments()
        self.caso_de_uso = RegisterUser(
            users=self.users,
            password_hasher=self.hasher,
            breached_passwords=self.breached,
            tokens=self.tokens,
            email_sender=self.email,
            clock=self.clock,
            legal_documents=self.legal,
        )


@pytest.fixture
def amb() -> Ambiente:
    return Ambiente()


def _comando(**mudancas: str) -> RegisterUserCommand:
    dados = {
        "name": "Ana Silva",
        "email": "ana@exemplo.com",
        "password": SENHA_BOA,
        "accepted_terms_version": "2026-12-01",
        "accepted_privacy_version": "2026-12-01",
    }
    dados.update(mudancas)
    return RegisterUserCommand(**dados)


def test_ca01_cadastro_cria_conta_pendente_e_envia_email(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert usuario.status is UserStatus.PENDING_VERIFICATION
    assert len(amb.email.sent) == 1
    assert amb.email.sent[0].to == usuario.email


def test_rnf01_senha_pura_nunca_e_guardada(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert SENHA_BOA not in usuario.password_hash
    assert usuario.password_hash == amb.hasher.hash(SENHA_BOA)


def test_rnf02_token_guardado_e_o_hash_e_o_email_leva_o_token_puro(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    token_enviado = amb.email.sent[0].raw_token
    assert usuario.email_verification_token_hash == amb.tokens.hash(token_enviado)
    assert usuario.email_verification_token_hash != token_enviado


def test_ca02_senha_vazada_e_recusada_sem_criar_conta(amb: Ambiente) -> None:
    with pytest.raises(BreachedPasswordError) as erro:
        amb.caso_de_uso.execute(_comando(password=SENHA_VAZADA))

    assert "vazament" in str(erro.value)
    assert amb.users.users == {}
    assert amb.email.sent == []


def test_senha_curta_e_recusada_antes_de_qualquer_efeito(amb: Ambiente) -> None:
    with pytest.raises(WeakPasswordError):
        amb.caso_de_uso.execute(_comando(password="curta"))

    assert amb.users.users == {}
    assert amb.email.sent == []


def test_rf12_consentimentos_ficam_registrados_com_versao_e_data(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    registrados = {(c.document, c.version, c.accepted_at) for c in usuario.consents}
    assert registrados == {
        (LegalDocument.TERMS_OF_USE, "2026-12-01", amb.clock.now()),
        (LegalDocument.PRIVACY_POLICY, "2026-12-01", amb.clock.now()),
    }


@pytest.mark.parametrize("campo", ["accepted_terms_version", "accepted_privacy_version"])
def test_rf01_aceite_de_versao_desatualizada_e_recusado(amb: Ambiente, campo: str) -> None:
    with pytest.raises(ConsentRequiredError):
        amb.caso_de_uso.execute(_comando(**{campo: "2025-01-01"}))

    assert amb.users.users == {}


def test_email_ja_cadastrado_nao_cria_outra_conta_nem_revela_existencia(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())
    amb.email.sent.clear()

    # Mesmo e-mail com outra capitalização: nenhum erro (para não revelar que existe),
    # nenhuma conta nova e nenhum e-mail enviado.
    amb.caso_de_uso.execute(_comando(email="ANA@exemplo.com", name="Outra Pessoa"))

    assert len(amb.users.users) == 1
    assert amb.email.sent == []


def test_email_ja_cadastrado_ainda_calcula_hash_para_nao_vazar_por_tempo(amb: Ambiente) -> None:
    amb.caso_de_uso.execute(_comando())
    chamadas_antes = amb.hasher.calls

    amb.caso_de_uso.execute(_comando())

    assert amb.hasher.calls == chamadas_antes + 1


def test_cadastro_simultaneo_do_mesmo_email_nao_gera_erro_nem_email(amb: Ambiente) -> None:
    """Corrida: outro cadastro com o mesmo e-mail entrou entre a checagem e a gravação.

    O banco recusa pela restrição de unicidade; o caso de uso trata como e-mail existente.
    """

    def add_que_colide(user: object) -> None:
        raise EmailAlreadyRegisteredError()

    amb.users.add = add_que_colide  # type: ignore[method-assign]

    amb.caso_de_uso.execute(_comando())

    assert amb.email.sent == []
