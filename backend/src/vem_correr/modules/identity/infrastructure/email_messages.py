"""Textos dos e-mails do módulo de identidade, comuns a todos os meios de envio.

Ficam num lugar só para que o arquivo de desenvolvimento e o provedor real mandem
exatamente a mesma mensagem.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EmailMessage:
    kind: str  # nome curto para logs: verification, password_reset, invitation
    subject: str
    body: str


class MessageComposer:
    def __init__(self, app_base_url: str) -> None:
        self._base_url = app_base_url.rstrip("/")

    def verification(self, name: str, raw_token: str) -> EmailMessage:
        return EmailMessage(
            "verification",
            subject="Confirme seu e-mail no Vem Correr",
            body=(
                f"Olá, {name}! Para ativar sua conta, acesse: "
                f"{self._base_url}/confirmar-email?token={raw_token} "
                "O link vale por 24 horas."
            ),
        )

    def password_reset(self, name: str, raw_token: str) -> EmailMessage:
        return EmailMessage(
            "password_reset",
            subject="Redefina sua senha no Vem Correr",
            body=(
                f"Olá, {name}! Para criar uma nova senha, acesse: "
                f"{self._base_url}/redefinir-senha?token={raw_token} "
                "O link vale por 1 hora e só pode ser usado uma vez. "
                "Se você não pediu a troca, ignore este e-mail: sua senha continua a mesma."
            ),
        )

    def invitation(
        self, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> EmailMessage:
        return EmailMessage(
            "invitation",
            subject=f"Convite para {organization_name} no Vem Correr",
            body=(
                f"{inviter_name} convidou você para fazer parte de {organization_name} no "
                f"Vem Correr. Para aceitar, acesse: {self._base_url}/convite?token={raw_token} "
                "Entre com a conta deste e-mail; se ainda não tiver conta, crie uma e depois "
                "volte a este link. O convite vale por 7 dias e só pode ser usado uma vez."
            ),
        )
