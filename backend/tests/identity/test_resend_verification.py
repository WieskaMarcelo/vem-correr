"""Caso de uso ResendVerification (ADR-0004: link de 24h com opção de reenviar)."""

from datetime import timedelta

from tests.identity.fakes import FixedClock
from tests.identity.test_register_user import Ambiente, _comando
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.domain.value_objects import EmailAddress


def _reenviar(amb: Ambiente, clock: FixedClock) -> ResendVerification:
    return ResendVerification(
        users=amb.users, tokens=amb.tokens, email_sender=amb.email, clock=clock
    )


def test_conta_pendente_recebe_novo_link_com_nova_validade() -> None:
    amb = Ambiente()
    amb.caso_de_uso.execute(_comando())
    token_antigo = amb.email.sent[0].raw_token
    depois = FixedClock(amb.clock.now() + timedelta(hours=30))

    _reenviar(amb, depois).execute("ana@exemplo.com")

    assert len(amb.email.sent) == 2
    token_novo = amb.email.sent[1].raw_token
    assert token_novo != token_antigo
    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert usuario.email_verification_expires_at == depois.now() + timedelta(hours=24)
    ConfirmEmail(users=amb.users, tokens=amb.tokens, clock=depois).execute(token_novo)


def test_email_desconhecido_nao_gera_erro_nem_envio() -> None:
    amb = Ambiente()

    _reenviar(amb, amb.clock).execute("ninguem@exemplo.com")

    assert amb.email.sent == []


def test_conta_ja_ativa_nao_recebe_link() -> None:
    amb = Ambiente()
    amb.caso_de_uso.execute(_comando())
    ConfirmEmail(users=amb.users, tokens=amb.tokens, clock=amb.clock).execute(
        amb.email.sent[0].raw_token
    )
    amb.email.sent.clear()

    _reenviar(amb, amb.clock).execute("ana@exemplo.com")

    assert amb.email.sent == []


def test_email_mal_formado_e_tratado_como_desconhecido() -> None:
    amb = Ambiente()

    _reenviar(amb, amb.clock).execute("isso-nao-e-email")

    assert amb.email.sent == []
