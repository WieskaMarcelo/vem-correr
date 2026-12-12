"""Objetos de valor: imutáveis, validados na criação e comparados pelo conteúdo."""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from vem_correr.modules.identity.domain.errors import InvalidEmailError, InvalidNameError

# Validação estrutural, propositalmente simples: a prova real de que o e-mail
# existe é a confirmação por link (RF-01), não uma expressão regular.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MAX_EMAIL_LENGTH = 254  # limite prático da RFC 5321
_MAX_NAME_LENGTH = 200


@dataclass(frozen=True, slots=True)
class EmailAddress:
    value: str

    @classmethod
    def parse(cls, raw: str) -> "EmailAddress":
        normalized = raw.strip().lower()
        if len(normalized) > _MAX_EMAIL_LENGTH or not _EMAIL_PATTERN.match(normalized):
            raise InvalidEmailError()
        return cls(normalized)


@dataclass(frozen=True, slots=True)
class PersonName:
    value: str

    @classmethod
    def parse(cls, raw: str) -> "PersonName":
        trimmed = raw.strip()
        if not trimmed or len(trimmed) > _MAX_NAME_LENGTH:
            raise InvalidNameError()
        return cls(trimmed)


class LegalDocument(StrEnum):
    """Documentos que exigem aceite (RF-12). Novos consentimentos entram aqui."""

    TERMS_OF_USE = "terms_of_use"
    PRIVACY_POLICY = "privacy_policy"


@dataclass(frozen=True, slots=True)
class Consent:
    document: LegalDocument
    version: str
    accepted_at: datetime
