import { useCallback, useEffect, useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { TextField } from '../../shared/ui/TextField';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../shared/ui/usePageTitle';
import {
  invitableRoles,
  organizationsApi,
  ROLE_LABELS,
  type Invitation,
  type Organization,
  type Role,
} from './api';

type Load =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'no-organization' }
  | { status: 'ready'; organization: Organization; invitations: Invitation[] };

const DATE = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR_MESSAGE;
}

async function loadInvitations(): Promise<Load> {
  const mine = await organizationsApi.listMine();
  const active = mine.organizations.find((o) => o.id === mine.activeOrganizationId);
  if (!active) return { status: 'no-organization' };
  const invitations =
    invitableRoles(active.role).length > 0 ? await organizationsApi.listInvitations() : [];
  return { status: 'ready', organization: active, invitations };
}

/** Convites da organização em uso (RF-08): convidar por e-mail, ver pendentes e cancelar. */
export function InvitationsPage() {
  usePageTitle('Convites');
  const [load, setLoad] = useState<Load>({ status: 'loading' });
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<Role>('athlete');
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const noticeRef = useFocusOnChange<HTMLDivElement>(notice);

  const refresh = useCallback(async () => {
    try {
      setLoad(await loadInvitations());
    } catch {
      setLoad({ status: 'error' });
    }
  }, []);

  useEffect(() => {
    let active = true;
    loadInvitations().then(
      (result) => {
        if (active) setLoad(result);
      },
      () => {
        if (active) setLoad({ status: 'error' });
      },
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleInvite(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    setNotice(null);
    if (!email.trim()) {
      setFieldError('Informe o e-mail da pessoa.');
      return;
    }
    setFieldError(null);
    setBusy(true);
    try {
      const created = await organizationsApi.invite(email, role);
      setEmail('');
      await refresh();
      setNotice(`Convite enviado para ${created.email}. O link vale por 7 dias.`);
    } catch (caught) {
      if (caught instanceof ApiError && caught.code === 'invalid_email') {
        setFieldError(caught.message);
      } else {
        setError(messageOf(caught));
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleCancel(invitation: Invitation) {
    if (busy) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      await organizationsApi.cancelInvitation(invitation.id);
      await refresh();
      setNotice(`Convite para ${invitation.email} cancelado. O link deixou de valer.`);
    } catch (caught) {
      setError(messageOf(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container page narrow">
      <h1>Convites</h1>
      {error ? (
        <Alert tone="error" ref={errorRef}>
          {error}
        </Alert>
      ) : null}
      {notice ? (
        <Alert tone="success" ref={noticeRef}>
          {notice}
        </Alert>
      ) : null}

      {load.status === 'loading' ? <p role="status">Carregando convites…</p> : null}
      {load.status === 'error' ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {load.status === 'no-organization' ? (
        <p className="note">
          Escolha ou crie uma organização em <Link to="/organizacoes">Minhas organizações</Link>{' '}
          para convidar pessoas.
        </p>
      ) : null}
      {load.status === 'ready' ? (
        <InvitationsContent
          load={load}
          busy={busy}
          email={email}
          role={role}
          fieldError={fieldError}
          onEmail={setEmail}
          onRole={setRole}
          onInvite={(event) => void handleInvite(event)}
          onCancel={(invitation) => void handleCancel(invitation)}
        />
      ) : null}
    </div>
  );
}

interface ContentProps {
  load: Extract<Load, { status: 'ready' }>;
  busy: boolean;
  email: string;
  role: Role;
  fieldError: string | null;
  onEmail: (value: string) => void;
  onRole: (value: Role) => void;
  onInvite: (event: SubmitEvent<HTMLFormElement>) => void;
  onCancel: (invitation: Invitation) => void;
}

function InvitationsContent({
  load,
  busy,
  email,
  role,
  fieldError,
  onEmail,
  onRole,
  onInvite,
  onCancel,
}: ContentProps) {
  const { organization, invitations } = load;
  const roles = invitableRoles(organization.role);

  if (roles.length === 0) {
    return (
      <p className="note">
        Em {organization.name}, seu papel é {ROLE_LABELS[organization.role]}. Só a pessoa
        responsável e quem treina podem convidar.
      </p>
    );
  }

  return (
    <>
      <p className="lead-small">
        Organização em uso: <strong>{organization.name}</strong>.{' '}
        {organization.role === 'coach'
          ? 'Como Treinador(a), você convida atletas.'
          : 'Você pode convidar atletas, treinadores e outras pessoas responsáveis.'}
      </p>

      <form className="form" onSubmit={onInvite} noValidate>
        <TextField
          label="E-mail da pessoa"
          name="email"
          type="email"
          autoComplete="off"
          inputMode="email"
          hint="Ela precisa entrar com a conta deste e-mail para aceitar."
          value={email}
          onChange={(event) => {
            onEmail(event.target.value);
          }}
          error={fieldError}
          required
        />
        {roles.length > 1 ? (
          <div className="field">
            <label htmlFor="invite-role">Papel</label>
            <select
              id="invite-role"
              value={role}
              onChange={(event) => {
                onRole(event.target.value as Role);
              }}
            >
              {roles.map((option) => (
                <option key={option} value={option}>
                  {ROLE_LABELS[option]}
                </option>
              ))}
            </select>
          </div>
        ) : null}
        <button type="submit" className="button button-primary" disabled={busy}>
          {busy ? 'Enviando…' : 'Enviar convite'}
        </button>
      </form>

      <h2>Convites pendentes</h2>
      {invitations.length === 0 ? (
        <p>Nenhum convite pendente.</p>
      ) : (
        <ul className="org-list" aria-label="Convites pendentes">
          {invitations.map((invitation) => (
            <li key={invitation.id} className="org-item">
              <div>
                <p className="org-name">{invitation.email}</p>
                <p className="org-role">
                  {ROLE_LABELS[invitation.role]} · vale até{' '}
                  {DATE.format(new Date(invitation.expiresAt))}
                </p>
              </div>
              <button
                type="button"
                className="button button-secondary"
                disabled={busy}
                onClick={() => {
                  onCancel(invitation);
                }}
              >
                Cancelar <span className="visually-hidden">convite para {invitation.email}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
