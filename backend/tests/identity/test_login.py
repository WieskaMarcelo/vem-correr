"""Casos de uso Login, Authenticate e Logout (RF-02, RNF-02, RNF-03; CA-01, CA-06, CA-21)."""

from datetime import timedelta

import pytest

from tests.identity.fakes import (
    FixedClock,
    InMemoryAuditLog,
    InMemoryLoginAttempts,
    InMemorySessionRepository,
)
from tests.identity.test_register_user import SENHA_BOA, Ambiente, _comando
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.sessions import Authenticate, Login, Logout
from vem_correr.modules.identity.domain.errors import (
    EmailNotVerifiedError,
    InvalidCredentialsError,
    NotAuthenticatedError,
    TooManyLoginAttemptsError,
)
from vem_correr.modules.identity.domain.session import SESSION_IDLE_TIMEOUT


class AmbienteLogin(Ambiente):
    def __init__(self, *, confirmar: bool = True) -> None:
        super().__init__()
        self.sessions = InMemorySessionRepository()
        self.attempts = InMemoryLoginAttempts()
        self.audit = InMemoryAuditLog()
        self.caso_de_uso.execute(_comando())
        if confirmar:
            ConfirmEmail(users=self.users, tokens=self.tokens, clock=self.clock).execute(
                self.email.sent[0].raw_token
            )

    def login(self, clock: FixedClock | None = None) -> Login:
        return Login(
            users=self.users,
            sessions=self.sessions,
            attempts=self.attempts,
            password_hasher=self.hasher,
            tokens=self.tokens,
            clock=clock or self.clock,
            audit=self.audit,
            dummy_password_hash=self.hasher.hash("senha-ficticia-para-tempo-constante"),
        )

    def authenticate(self, clock: FixedClock | None = None) -> Authenticate:
        return Authenticate(
            users=self.users, sessions=self.sessions, tokens=self.tokens, clock=clock or self.clock
        )

    def logout(self) -> Logout:
        return Logout(sessions=self.sessions, tokens=self.tokens)


def test_login_valido_cria_sessao_e_guarda_so_o_hash_do_token() -> None:
    amb = AmbienteLogin()

    resultado = amb.login().execute("ana@exemplo.com", SENHA_BOA)

    assert resultado.raw_session_token not in amb.sessions.sessions
    assert amb.tokens.hash(resultado.raw_session_token) in amb.sessions.sessions


def test_email_e_normalizado_no_login() -> None:
    amb = AmbienteLogin()
    amb.login().execute("  ANA@Exemplo.com ", SENHA_BOA)
    assert len(amb.sessions.sessions) == 1


def test_senha_errada_e_recusada_com_mensagem_generica() -> None:
    amb = AmbienteLogin()
    with pytest.raises(InvalidCredentialsError) as erro:
        amb.login().execute("ana@exemplo.com", "senha-errada-123")
    assert str(erro.value) == "E-mail ou senha incorretos."
    assert amb.sessions.sessions == {}


def test_email_inexistente_tem_o_mesmo_erro_e_ainda_calcula_hash() -> None:
    amb = AmbienteLogin()
    chamadas = amb.hasher.calls

    with pytest.raises(InvalidCredentialsError) as erro:
        amb.login().execute("ninguem@exemplo.com", SENHA_BOA)

    assert str(erro.value) == "E-mail ou senha incorretos."
    assert amb.hasher.calls > chamadas  # verificação contra hash fictício


def test_email_mal_formado_e_credencial_invalida() -> None:
    amb = AmbienteLogin()
    with pytest.raises(InvalidCredentialsError):
        amb.login().execute("isso-nao-e-email", SENHA_BOA)


def test_ca01_login_recusado_ate_a_confirmacao_do_email() -> None:
    amb = AmbienteLogin(confirmar=False)
    with pytest.raises(EmailNotVerifiedError):
        amb.login().execute("ana@exemplo.com", SENHA_BOA)
    assert amb.sessions.sessions == {}


def test_conta_pendente_com_senha_errada_nao_revela_a_pendencia() -> None:
    amb = AmbienteLogin(confirmar=False)
    with pytest.raises(InvalidCredentialsError):
        amb.login().execute("ana@exemplo.com", "senha-errada-123")


def test_ca06_cinco_falhas_bloqueiam_a_sexta_tentativa_mesmo_com_senha_certa() -> None:
    amb = AmbienteLogin()
    login = amb.login()
    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            login.execute("ana@exemplo.com", "senha-errada-123")

    with pytest.raises(TooManyLoginAttemptsError) as erro:
        login.execute("ana@exemplo.com", SENHA_BOA)

    assert erro.value.retry_after_seconds == 30
    assert amb.sessions.sessions == {}


def test_bloqueio_vale_tambem_para_email_inexistente() -> None:
    amb = AmbienteLogin()
    login = amb.login()
    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            login.execute("ninguem@exemplo.com", SENHA_BOA)
    with pytest.raises(TooManyLoginAttemptsError):
        login.execute("ninguem@exemplo.com", SENHA_BOA)


def test_depois_do_atraso_o_login_volta_a_funcionar_e_zera_as_falhas() -> None:
    amb = AmbienteLogin()
    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            amb.login().execute("ana@exemplo.com", "senha-errada-123")
    depois = FixedClock(amb.clock.now() + timedelta(seconds=31))

    amb.login(depois).execute("ana@exemplo.com", SENHA_BOA)

    assert amb.attempts.failures == {}


def test_authenticate_devolve_o_usuario_e_renova_a_sessao() -> None:
    amb = AmbienteLogin()
    token = amb.login().execute("ana@exemplo.com", SENHA_BOA).raw_session_token
    depois = FixedClock(amb.clock.now() + timedelta(days=20))

    usuario = amb.authenticate(depois).execute(token).user

    assert usuario.email.value == "ana@exemplo.com"
    sessao = amb.sessions.get_by_token_hash(amb.tokens.hash(token))
    assert sessao is not None
    assert sessao.last_seen_at == depois.now()


def test_token_desconhecido_nao_autentica() -> None:
    amb = AmbienteLogin()
    with pytest.raises(NotAuthenticatedError):
        amb.authenticate().execute("token-inventado")


def test_sessao_inativa_por_mais_de_30_dias_expira_e_e_apagada() -> None:
    amb = AmbienteLogin()
    token = amb.login().execute("ana@exemplo.com", SENHA_BOA).raw_session_token
    muito_depois = FixedClock(amb.clock.now() + SESSION_IDLE_TIMEOUT + timedelta(seconds=1))

    with pytest.raises(NotAuthenticatedError):
        amb.authenticate(muito_depois).execute(token)
    assert amb.sessions.sessions == {}


def test_ca21_logout_invalida_a_sessao_no_servidor() -> None:
    amb = AmbienteLogin()
    token = amb.login().execute("ana@exemplo.com", SENHA_BOA).raw_session_token

    amb.logout().execute(token)

    with pytest.raises(NotAuthenticatedError):
        amb.authenticate().execute(token)


def test_logout_com_token_desconhecido_nao_falha() -> None:
    amb = AmbienteLogin()
    amb.logout().execute("token-inventado")


def test_sessao_de_usuario_removido_nao_autentica() -> None:
    amb = AmbienteLogin()
    token = amb.login().execute("ana@exemplo.com", SENHA_BOA).raw_session_token
    amb.users.users.clear()

    with pytest.raises(NotAuthenticatedError):
        amb.authenticate().execute(token)
