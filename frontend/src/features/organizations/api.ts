/**
 * Organizações vistas pelo front-end (RF-06, RF-07). Os tipos espelham
 * OrganizationResponse e MyOrganizationsResponse do backend (identity/interface/http.py).
 */
import { ApiError, apiRequest } from '../../shared/api/http';

export type Role = 'owner' | 'coach' | 'athlete';

export interface Organization {
  id: string;
  name: string;
  role: Role;
}

export interface MyOrganizations {
  organizations: Organization[];
  activeOrganizationId: string | null;
}

const BASE = '/v1/identity';
const ROLES: readonly string[] = ['owner', 'coach', 'athlete'];

function unexpected(): never {
  throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
}

function asOrganization(payload: unknown): Organization {
  if (typeof payload !== 'object' || payload === null) unexpected();
  const { id, name, role } = payload as Record<string, unknown>;
  if (typeof id !== 'string' || typeof name !== 'string' || typeof role !== 'string') {
    unexpected();
  }
  if (!ROLES.includes(role)) unexpected();
  return { id, name, role: role as Role };
}

export interface Invitation {
  id: string;
  email: string;
  role: Role;
  expiresAt: string;
}

function asInvitation(payload: unknown): Invitation {
  if (typeof payload !== 'object' || payload === null) unexpected();
  const { id, email, role, expires_at } = payload as Record<string, unknown>;
  if (
    typeof id !== 'string' ||
    typeof email !== 'string' ||
    typeof role !== 'string' ||
    typeof expires_at !== 'string' ||
    !ROLES.includes(role)
  ) {
    unexpected();
  }
  return { id, email, role: role as Role, expiresAt: expires_at };
}

export interface Member {
  id: string;
  name: string;
  email: string;
  role: Role;
}

function asMember(payload: unknown): Member {
  if (typeof payload !== 'object' || payload === null) unexpected();
  const { id, name, email, role } = payload as Record<string, unknown>;
  if (
    typeof id !== 'string' ||
    typeof name !== 'string' ||
    typeof email !== 'string' ||
    typeof role !== 'string' ||
    !ROLES.includes(role)
  ) {
    unexpected();
  }
  return { id, name, email, role: role as Role };
}

export interface AuditEvent {
  id: string;
  action: string;
  occurredAt: string;
  actorName: string | null;
}

function asAuditEvent(payload: unknown): AuditEvent {
  if (typeof payload !== 'object' || payload === null) unexpected();
  const { id, action, occurred_at, actor_name } = payload as Record<string, unknown>;
  if (
    typeof id !== 'string' ||
    typeof action !== 'string' ||
    typeof occurred_at !== 'string' ||
    (actor_name !== null && typeof actor_name !== 'string')
  ) {
    unexpected();
  }
  return { id, action, occurredAt: occurred_at, actorName: actor_name };
}

export const organizationsApi = {
  /** Log de auditoria da organização em uso, mais recente primeiro (RF-15; só Owner). */
  async listAuditEvents(): Promise<AuditEvent[]> {
    const payload = await apiRequest('GET', `${BASE}/audit-events`);
    if (typeof payload !== 'object' || payload === null) unexpected();
    const { events } = payload as Record<string, unknown>;
    if (!Array.isArray(events)) unexpected();
    return events.map(asAuditEvent);
  },

  async listMembers(): Promise<Member[]> {
    const payload = await apiRequest('GET', `${BASE}/members`);
    if (typeof payload !== 'object' || payload === null) unexpected();
    const { members } = payload as Record<string, unknown>;
    if (!Array.isArray(members)) unexpected();
    return members.map(asMember);
  },

  async changeRole(id: string, role: Role): Promise<Member> {
    return asMember(
      await apiRequest('PATCH', `${BASE}/members/${encodeURIComponent(id)}`, { role }),
    );
  },

  async removeMember(id: string): Promise<void> {
    await apiRequest('DELETE', `${BASE}/members/${encodeURIComponent(id)}`);
  },

  async leaveActive(): Promise<void> {
    await apiRequest('DELETE', `${BASE}/members/me`);
  },

  async listMine(): Promise<MyOrganizations> {
    const payload = await apiRequest('GET', `${BASE}/organizations`);
    if (typeof payload !== 'object' || payload === null) unexpected();
    const { organizations, active_organization_id } = payload as Record<string, unknown>;
    if (!Array.isArray(organizations)) unexpected();
    if (active_organization_id !== null && typeof active_organization_id !== 'string') {
      unexpected();
    }
    return {
      organizations: organizations.map(asOrganization),
      activeOrganizationId: active_organization_id,
    };
  },

  async create(name: string): Promise<Organization> {
    return asOrganization(await apiRequest('POST', `${BASE}/organizations`, { name }));
  },

  async listInvitations(): Promise<Invitation[]> {
    const payload = await apiRequest('GET', `${BASE}/invitations`);
    if (typeof payload !== 'object' || payload === null) unexpected();
    const { invitations } = payload as Record<string, unknown>;
    if (!Array.isArray(invitations)) unexpected();
    return invitations.map(asInvitation);
  },

  async invite(email: string, role: Role): Promise<Invitation> {
    return asInvitation(await apiRequest('POST', `${BASE}/invitations`, { email, role }));
  },

  async cancelInvitation(id: string): Promise<void> {
    await apiRequest('DELETE', `${BASE}/invitations/${encodeURIComponent(id)}`);
  },

  async acceptInvitation(token: string): Promise<Organization> {
    return asOrganization(await apiRequest('POST', `${BASE}/invitation-acceptances`, { token }));
  },

  async switchActive(organizationId: string): Promise<Organization> {
    return asOrganization(
      await apiRequest('PUT', `${BASE}/sessions/current/active-organization`, {
        organization_id: organizationId,
      }),
    );
  },
};

/** Nome do papel em português, para a tela (a API usa os nomes do modelo). */
export const ROLE_LABELS: Record<Role, string> = {
  owner: 'Responsável',
  coach: 'Treinador(a)',
  athlete: 'Atleta',
};

/** Papéis que cada papel pode convidar (RF-10). Espelha a regra do backend. */
export function invitableRoles(role: Role): Role[] {
  if (role === 'owner') return ['athlete', 'coach', 'owner'];
  if (role === 'coach') return ['athlete'];
  return [];
}
