"""Recuperação de senha (RF-03, RF-04, RNF-01, RNF-02; CA-03, CA-04, CA-05).

Decisões aceitas pelo Marcelo em 2026-12-18: link de 1 hora; novo
pedido cancela o anterior; a troca encerra todas as sessões; confirma e-mail pendente.
"""

from datetime import timedelta

import pytest

from tests.identity.fakes import FixedClock
from tests.identity.test_login import AmbienteLogin
from tests.identity.test_register_user import SENHA_BOA
from vem_correr.modules.identity.application.password_reset import (
    RequestPasswordReset,
    ResetPassword,
)
from vem_correr.modules.identity.domain.errors import (
    BreachedPasswordError,
    ExpiredPasswordResetTokenError,
    InvalidCredentialsError,
    InvalidPasswordResetTokenError,
    WeakPasswordError,
)
from vem_correr.modules.identity.domain.user import PASSWORD_RESET_TOKEN_TTL
from vem_correr.modules.identity.domain.value_objects import EmailAddress

NOVA_SENHA = "outra frase longa para correr"


class AmbienteReset(AmbienteLogin):
    def pedir(self, email: str = "ana@exemplo.com", clock: FixedClock | None = None) -> None:
        RequestPasswordReset(
            users=self.users,
            tokens=self.tokens,
            email_sender=self.email,
            clock=clock or self.clock,
            audit=self.audit,
        ).execute(email)

    def redefinir(
        self, token: str, senha: str = NOVA_SENHA, clock: FixedClock | None = None
    ) -> None:
        ResetPassword(
            users=self.users,
            sessions=self.sessions,
            attempts=self.attempts,
            password_hasher=self.hasher,
            breached_passwords=self.breached,
            tokens=self.tokens,
            clock=clock or self.clock,
            audit=self.audit,
        ).execute(token, senha)

    @property
    def ultimo_link(self) -> str:
        return self.email.password_resets[-1].raw_token


def test_validade_do_link_e_curta() -> None:
    assert timedelta(hours=1) == PASSWORD_RESET_TOKEN_TTL


def test_conta_existente_recebe_link_e_troca_a_senha() -> None:
    amb = AmbienteReset()

    amb.pedir()
    amb.redefinir(amb.ultimo_link)

    assert amb.email.password_resets[0].to == EmailAddress.parse("ana@exemplo.com")
    amb.login().execute("ana@exemplo.com", NOVA_SENHA)
    with pytest.raises(InvalidCredentialsError):
        amb.login().execute("ana@exemplo.com", SENHA_BOA)


def test_ca03_email_desconhecido_nao_gera_erro_nem_envio() -> None:
    amb = AmbienteReset()

    amb.pedir("ninguem@exemplo.com")
    amb.pedir("isso-nao-e-email")

    assert amb.email.password_resets == []


def test_ca04_link_usado_nao_funciona_de_novo() -> None:
    amb = AmbienteReset()
    amb.pedir()
    link = amb.ultimo_link
    amb.redefinir(link)

    with pytest.raises(InvalidPasswordResetTokenError):
        amb.redefinir(link, "mais uma frase bem longa")


def test_ca04_link_vencido_e_recusado_e_continua_inutil() -> None:
    amb = AmbienteReset()
    amb.pedir()
    depois = FixedClock(amb.clock.now() + PASSWORD_RESET_TOKEN_TTL + timedelta(seconds=1))

    with pytest.raises(ExpiredPasswordResetTokenError):
        amb.redefinir(amb.ultimo_link, clock=depois)

    amb.login().execute("ana@exemplo.com", SENHA_BOA)


def test_link_no_limite_da_validade_ainda_funciona() -> None:
    amb = AmbienteReset()
    amb.pedir()

    amb.redefinir(amb.ultimo_link, clock=FixedClock(amb.clock.now() + PASSWORD_RESET_TOKEN_TTL))


def test_novo_pedido_cancela_o_link_anterior() -> None:
    amb = AmbienteReset()
    amb.pedir()
    antigo = amb.ultimo_link
    amb.pedir()

    with pytest.raises(InvalidPasswordResetTokenError):
        amb.redefinir(antigo)
    amb.redefinir(amb.ultimo_link)


def test_token_desconhecido_e_recusado() -> None:
    amb = AmbienteReset()

    with pytest.raises(InvalidPasswordResetTokenError):
        amb.redefinir("token-inventado")


def test_ca05_troca_de_senha_encerra_todas_as_sessoes() -> None:
    amb = AmbienteReset()
    celular = amb.login().execute("ana@exemplo.com", SENHA_BOA)
    computador = amb.login().execute("ana@exemplo.com", SENHA_BOA)
    assert len(amb.sessions.sessions) == 2

    amb.pedir()
    amb.redefinir(amb.ultimo_link)

    assert amb.sessions.sessions == {}
    assert celular.raw_session_token != computador.raw_session_token


def test_nova_senha_segue_a_politica() -> None:
    amb = AmbienteReset()
    amb.breached.breached.add("senha vazada conhecida")
    amb.pedir()

    with pytest.raises(WeakPasswordError):
        amb.redefinir(amb.ultimo_link, "curta")
    with pytest.raises(BreachedPasswordError):
        amb.redefinir(amb.ultimo_link, "senha vazada conhecida")

    amb.redefinir(amb.ultimo_link)  # o link continua valendo depois de uma senha recusada


def test_senha_guardada_so_como_hash() -> None:
    amb = AmbienteReset()
    amb.pedir()
    amb.redefinir(amb.ultimo_link)

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert NOVA_SENHA not in usuario.password_hash
    assert usuario.password_reset_token_hash is None
    assert usuario.password_reset_expires_at is None


def test_redefinir_confirma_email_pendente() -> None:
    amb = AmbienteReset(confirmar=False)
    amb.pedir()

    amb.redefinir(amb.ultimo_link)

    amb.login().execute("ana@exemplo.com", NOVA_SENHA)
    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert not usuario.is_pending_verification
    assert usuario.email_verification_token_hash is None


def test_redefinir_libera_bloqueio_de_login() -> None:
    amb = AmbienteReset()
    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            amb.login().execute("ana@exemplo.com", "senha errada qualquer")
    amb.pedir()

    amb.redefinir(amb.ultimo_link)

    amb.login().execute("ana@exemplo.com", NOVA_SENHA)
