"""Política de senha (RNF-01).

O mínimo de 10 caracteres vem do requisito. O máximo existe para evitar que
senhas gigantes sejam usadas para sobrecarregar o servidor no cálculo do hash.
A verificação de senhas vazadas depende de serviço externo, por isso fica no
caso de uso, através de uma porta.
"""

from vem_correr.modules.identity.domain.errors import WeakPasswordError

MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128


def validate_password(raw_password: str) -> None:
    if len(raw_password) < MIN_PASSWORD_LENGTH:
        raise WeakPasswordError(f"A senha precisa ter pelo menos {MIN_PASSWORD_LENGTH} caracteres.")
    if len(raw_password) > MAX_PASSWORD_LENGTH:
        raise WeakPasswordError(f"A senha pode ter no máximo {MAX_PASSWORD_LENGTH} caracteres.")
