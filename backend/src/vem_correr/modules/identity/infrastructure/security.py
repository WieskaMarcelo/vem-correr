"""Adaptadores de segurança (RNF-01, RNF-02)."""

import hashlib
import secrets

from argon2 import PasswordHasher as _Argon2
from argon2.exceptions import VerificationError


class Argon2PasswordHasher:
    """Hash de senha com Argon2id, usando os parâmetros padrão recomendados pela biblioteca."""

    def __init__(self) -> None:
        self._argon2 = _Argon2()

    def hash(self, raw_password: str) -> str:
        return self._argon2.hash(raw_password)

    def verify(self, password_hash: str, raw_password: str) -> bool:
        try:
            return self._argon2.verify(password_hash, raw_password)
        except VerificationError:
            return False


class SecureTokenService:
    """Tokens de uso único com 256 bits aleatórios (o RNF-02 exige no mínimo 128).

    Guardamos só o SHA-256 do token. Para um valor aleatório desse tamanho, um hash
    rápido basta: não há como adivinhá-lo por força bruta, ao contrário de uma senha.
    """

    def generate(self) -> str:
        return secrets.token_urlsafe(32)

    def hash(self, raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode()).hexdigest()
