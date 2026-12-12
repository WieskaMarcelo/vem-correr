"""Adaptadores de segurança reais (RNF-01: Argon2id; RNF-02: tokens de 128+ bits)."""

from vem_correr.modules.identity.infrastructure.security import (
    Argon2PasswordHasher,
    SecureTokenService,
)


def test_hash_de_senha_usa_argon2id_e_nao_contem_a_senha() -> None:
    hasher = Argon2PasswordHasher()
    resultado = hasher.hash("corrida-longa-42")
    assert resultado.startswith("$argon2id$")
    assert "corrida-longa-42" not in resultado


def test_hash_de_senha_usa_sal_aleatorio() -> None:
    hasher = Argon2PasswordHasher()
    assert hasher.hash("corrida-longa-42") != hasher.hash("corrida-longa-42")


def test_hash_de_senha_pode_ser_verificado() -> None:
    hasher = Argon2PasswordHasher()
    resultado = hasher.hash("corrida-longa-42")
    assert hasher.verify(resultado, "corrida-longa-42")
    assert not hasher.verify(resultado, "outra-senha-qualquer")


def test_token_tem_pelo_menos_128_bits_e_nao_se_repete() -> None:
    servico = SecureTokenService()
    tokens = {servico.generate() for _ in range(100)}
    assert len(tokens) == 100
    # token_urlsafe(32) gera 32 bytes = 256 bits, codificados em ~43 caracteres base64.
    assert all(len(t) >= 43 for t in tokens)


def test_hash_do_token_e_deterministico_e_diferente_do_token() -> None:
    servico = SecureTokenService()
    token = servico.generate()
    assert servico.hash(token) == servico.hash(token)
    assert servico.hash(token) != token
