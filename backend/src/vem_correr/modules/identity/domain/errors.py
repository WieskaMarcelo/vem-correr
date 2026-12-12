"""Erros de domínio do módulo de identidade.

As mensagens são escritas para o usuário final (pt-BR), pois a camada de
interface as repassa sem expor detalhes internos.
"""


class IdentityError(Exception):
    """Base de todos os erros de regra de negócio do módulo."""


class InvalidEmailError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Informe um e-mail válido.")


class InvalidNameError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Informe um nome com até 200 caracteres.")


class WeakPasswordError(IdentityError):
    pass


class BreachedPasswordError(IdentityError):
    def __init__(self) -> None:
        super().__init__(
            "Esta senha já apareceu em vazamentos de dados conhecidos e não é segura. "
            "Escolha outra senha."
        )


class ConsentRequiredError(IdentityError):
    def __init__(self) -> None:
        super().__init__(
            "É preciso aceitar as versões vigentes dos Termos de Uso e da Política de Privacidade."
        )


class InvalidVerificationTokenError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Link de confirmação inválido ou já utilizado.")


class ExpiredVerificationTokenError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Este link de confirmação venceu. Peça um novo link.")


class EmailAlreadyRegisteredError(IdentityError):
    """Uso interno: nunca é mostrado ao usuário, para não revelar quem tem conta."""

    def __init__(self) -> None:
        super().__init__("E-mail já cadastrado.")
