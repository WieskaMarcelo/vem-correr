/**
 * Contrato do módulo de identidade visto pelo front-end (RF-01, RF-02, RF-03 e RF-06).
 * Os tipos espelham os modelos Pydantic de backend/.../identity/interface/http.py.
 */
import { ApiError, apiRequest } from '../../shared/api/http';

export interface User {
  id: string;
  name: string;
  email: string;
}

export type Role = 'owner' | 'coach' | 'athlete';

export interface Organization {
  id: string;
  name: string;
  role: Role;
}

export interface LegalDocuments {
  terms_of_use: string;
  privacy_policy: string;
}

export interface Registration {
  name: string;
  email: string;
  password: string;
  accepted_terms_version: string;
  accepted_privacy_version: string;
}

const BASE = '/v1/identity';

function messageOf(payload: unknown): string {
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const { detail } = payload;
    if (typeof detail === 'string') return detail;
  }
  throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
}

function asUser(payload: unknown): User {
  if (typeof payload === 'object' && payload !== null) {
    const { id, name, email } = payload as Record<string, unknown>;
    if (typeof id === 'string' && typeof name === 'string' && typeof email === 'string') {
      return { id, name, email };
    }
  }
  throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
}

const ROLES: readonly string[] = ['owner', 'coach', 'athlete'];

function asOrganization(payload: unknown): Organization {
  if (typeof payload === 'object' && payload !== null) {
    const { id, name, role } = payload as Record<string, unknown>;
    if (
      typeof id === 'string' &&
      typeof name === 'string' &&
      typeof role === 'string' &&
      ROLES.includes(role)
    ) {
      return { id, name, role: role as Role };
    }
  }
  throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
}

export const identityApi = {
  async legalDocuments(): Promise<LegalDocuments> {
    const payload = (await apiRequest('GET', `${BASE}/legal-documents`)) as Record<string, unknown>;
    const { terms_of_use, privacy_policy } = payload;
    if (typeof terms_of_use !== 'string' || typeof privacy_policy !== 'string') {
      throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
    }
    return { terms_of_use, privacy_policy };
  },

  async register(data: Registration): Promise<string> {
    return messageOf(await apiRequest('POST', `${BASE}/registrations`, data));
  },

  async confirmEmail(token: string): Promise<string> {
    return messageOf(await apiRequest('POST', `${BASE}/email-verifications`, { token }));
  },

  async resendVerification(email: string): Promise<string> {
    return messageOf(await apiRequest('POST', `${BASE}/verification-resends`, { email }));
  },

  async requestPasswordReset(email: string): Promise<string> {
    return messageOf(await apiRequest('POST', `${BASE}/password-resets`, { email }));
  },

  async resetPassword(token: string, password: string): Promise<string> {
    return messageOf(
      await apiRequest('POST', `${BASE}/password-reset-confirmations`, { token, password }),
    );
  },

  async login(email: string, password: string): Promise<User> {
    const payload = await apiRequest('POST', `${BASE}/sessions`, { email, password });
    const user =
      typeof payload === 'object' && payload !== null ? (payload as { user?: unknown }).user : null;
    return asUser(user);
  },

  async logout(): Promise<void> {
    await apiRequest('DELETE', `${BASE}/sessions/current`);
  },

  /** Usuário da sessão atual, ou null quando não há sessão válida. */
  async currentUser(): Promise<User | null> {
    try {
      return asUser(await apiRequest('GET', `${BASE}/me`));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null;
      throw error;
    }
  },

  async myOrganizations(): Promise<Organization[]> {
    const payload = await apiRequest('GET', `${BASE}/organizations`);
    const list =
      typeof payload === 'object' && payload !== null
        ? (payload as { organizations?: unknown }).organizations
        : null;
    if (!Array.isArray(list)) {
      throw new ApiError(500, 'unexpected', 'Resposta inesperada do servidor.', null);
    }
    return list.map(asOrganization);
  },

  async createOrganization(name: string): Promise<Organization> {
    return asOrganization(await apiRequest('POST', `${BASE}/organizations`, { name }));
  },
};
