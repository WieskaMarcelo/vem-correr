"""Adaptadores simples de relógio e de catálogo de documentos legais."""

from datetime import UTC, datetime

from vem_correr.modules.identity.domain.value_objects import LegalDocument


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class StaticLegalDocumentCatalog:
    """Versões vigentes vindas da configuração (RF-12)."""

    def __init__(self, versions: dict[LegalDocument, str]) -> None:
        self._versions = dict(versions)

    def current_version(self, document: LegalDocument) -> str:
        return self._versions[document]
