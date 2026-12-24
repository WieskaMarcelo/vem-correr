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


class InvalidCredentialsError(IdentityError):
    """Mesma mensagem para e-mail inexistente e senha errada: não revela quem tem conta."""

    def __init__(self) -> None:
        super().__init__("E-mail ou senha incorretos.")


class EmailNotVerifiedError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Confirme seu e-mail antes de entrar. Se precisar, peça um novo link.")


class TooManyLoginAttemptsError(IdentityError):
    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            f"Muitas tentativas de login. Tente de novo em {retry_after_seconds} segundos."
        )


class NotAuthenticatedError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Sessão inválida ou expirada. Entre novamente.")


class InvalidPasswordResetTokenError(IdentityError):
    def __init__(self) -> None:
        super().__init__(
            "Link de redefinição de senha inválido ou já utilizado. Peça um novo link."
        )


class ExpiredPasswordResetTokenError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Este link de redefinição de senha venceu. Peça um novo link.")


class TooManyRequestsError(IdentityError):
    """Limite por IP nas rotas públicas (RNF-03)."""

    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            "Muitos pedidos vindos da sua rede. Por segurança, "
            f"tente de novo em {_describe_wait(retry_after_seconds)}."
        )


class InvalidOrganizationNameError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Informe um nome de organização com 2 a 120 caracteres.")


class OrganizationNotFoundError(IdentityError):
    """RF-11: a mesma resposta para organização inexistente e para a de outra pessoa."""

    def __init__(self) -> None:
        super().__init__("Organização não encontrada.")


class NoActiveOrganizationError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Escolha uma organização em Minhas organizações antes de continuar.")


class ActionNotAllowedError(IdentityError):
    """RF-10: negação por padrão. Dentro da própria organização, o papel não permite."""

    def __init__(self) -> None:
        super().__init__("Seu papel nesta organização não permite esta ação.")


class AlreadyMemberError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Esta pessoa já faz parte da organização.")


class InvitationNotFoundError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Convite não encontrado.")


class InvalidInvitationTokenError(IdentityError):
    """Mesmo texto para link inexistente, usado, cancelado ou de outro e-mail (RF-08)."""

    def __init__(self) -> None:
        super().__init__(
            "Convite inválido, já usado ou cancelado. Confira se você entrou com a conta "
            "do e-mail que recebeu o convite."
        )


class ExpiredInvitationError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Este convite venceu. Peça um novo convite a quem convidou você.")


class LastOwnerError(IdentityError):
    """CA-08: toda organização tem sempre pelo menos um Owner (RF-06)."""

    def __init__(self) -> None:
        super().__init__(
            "A organização precisa de pelo menos uma pessoa responsável. "
            "Torne outra pessoa responsável antes."
        )


class MemberNotFoundError(IdentityError):
    def __init__(self) -> None:
        super().__init__("Pessoa não encontrada nesta organização.")


def _describe_wait(seconds: int) -> str:
    if seconds < 60:
        return "1 segundo" if seconds == 1 else f"{seconds} segundos"
    minutes = -(-seconds // 60)  # arredonda para cima
    return "1 minuto" if minutes == 1 else f"{minutes} minutos"
