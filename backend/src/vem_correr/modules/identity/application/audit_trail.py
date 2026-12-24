"""Log de auditoria da organização ativa, visível só para o Owner (RF-10, RF-15)."""

from uuid import UUID

from vem_correr.modules.identity.application.invitations import enter_active_organization
from vem_correr.modules.identity.application.ports import (
    AuditTrail,
    OrganizationRepository,
    TenantScope,
)
from vem_correr.modules.identity.domain.audit import AuditEntry
from vem_correr.modules.identity.domain.organization import ensure_can_view_audit
from vem_correr.modules.identity.domain.session import Session

# Os eventos mais recentes. Paginação entra quando o volume pedir.
AUDIT_PAGE_SIZE = 100


class ListAuditEvents:
    def __init__(
        self, *, organizations: OrganizationRepository, tenant: TenantScope, trail: AuditTrail
    ) -> None:
        self._organizations = organizations
        self._tenant = tenant
        self._trail = trail

    def execute(self, *, user_id: UUID, session: Session) -> list[AuditEntry]:
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        ensure_can_view_audit(mine.role)
        return self._trail.recent(mine.organization.id, limit=AUDIT_PAGE_SIZE)
