import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../shared/ui/usePageTitle';
import { useSession } from '../identity/session';
import { organizationsApi, ROLE_LABELS, type Member, type Organization, type Role } from './api';

type Load =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'no-organization' }
  | { status: 'not-allowed'; organization: Organization }
  | { status: 'ready'; organization: Organization; members: Member[] };

const ROLES: Role[] = ['athlete', 'coach', 'owner'];

async function loadMembers(): Promise<Load> {
  const mine = await organizationsApi.listMine();
  const active = mine.organizations.find((o) => o.id === mine.activeOrganizationId);
  if (!active) return { status: 'no-organization' };
  if (active.role === 'athlete') return { status: 'not-allowed', organization: active };
  return { status: 'ready', organization: active, members: await organizationsApi.listMembers() };
}

/**
 * Membros da organização em uso (RF-09, RF-10). O Owner muda papéis e remove pessoas;
 * o Coach só vê os atletas. A organização nunca fica sem Owner (CA-08).
 */
export function MembersPage() {
  usePageTitle('Membros');
  const { session } = useSession();
  const [load, setLoad] = useState<Load>({ status: 'loading' });
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Remover pede um segundo clique no mesmo botão.
  const [confirmRemove, setConfirmRemove] = useState<string | null>(null);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const noticeRef = useFocusOnChange<HTMLDivElement>(notice);

  const refresh = useCallback(async () => {
    try {
      setLoad(await loadMembers());
    } catch {
      setLoad({ status: 'error' });
    }
  }, []);

  useEffect(() => {
    let active = true;
    loadMembers().then(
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

  async function run(action: () => Promise<string>) {
    if (busy) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const message = await action();
      await refresh();
      setNotice(message);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : GENERIC_ERROR_MESSAGE);
    } finally {
      setBusy(false);
    }
  }

  const myEmail = session.status === 'authenticated' ? session.user.email : null;

  return (
    <div className="container page narrow">
      <h1>Membros</h1>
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
      {load.status === 'loading' ? <p role="status">Carregando membros…</p> : null}
      {load.status === 'error' ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {load.status === 'no-organization' ? (
        <p className="note">
          Escolha ou crie uma organização em <Link to="/organizacoes">Minhas organizações</Link>.
        </p>
      ) : null}
      {load.status === 'not-allowed' ? (
        <p className="note">
          Em {load.organization.name}, seu papel é Atleta. A lista de membros fica com a pessoa
          responsável e com quem treina.
        </p>
      ) : null}
      {load.status === 'ready' ? (
        <>
          <p className="lead-small">
            Organização em uso: <strong>{load.organization.name}</strong>.{' '}
            {load.organization.role === 'coach'
              ? 'Como Treinador(a), você vê os atletas.'
              : 'Você pode mudar papéis e remover pessoas. Quem sai perde o acesso na hora.'}
          </p>
          {load.members.length === 0 ? (
            <p>Nenhum atleta ainda.</p>
          ) : (
            <ul className="org-list" aria-label="Membros">
              {load.members.map((member) => (
                <li key={member.id} className="org-item">
                  <div>
                    <p className="org-name">
                      {member.name}
                      {member.email === myEmail ? ' (você)' : ''}
                    </p>
                    <p className="org-role">{member.email}</p>
                  </div>
                  {load.organization.role === 'owner' ? (
                    <div className="member-actions">
                      <label className="visually-hidden" htmlFor={`papel-${member.id}`}>
                        Papel de {member.name}
                      </label>
                      <select
                        id={`papel-${member.id}`}
                        value={member.role}
                        disabled={busy}
                        onChange={(event) => {
                          const role = event.target.value as Role;
                          void run(async () => {
                            await organizationsApi.changeRole(member.id, role);
                            return `${member.name} agora é ${ROLE_LABELS[role]}.`;
                          });
                        }}
                      >
                        {ROLES.map((role) => (
                          <option key={role} value={role}>
                            {ROLE_LABELS[role]}
                          </option>
                        ))}
                      </select>
                      {member.email === myEmail ? null : (
                        <button
                          type="button"
                          className="button button-secondary"
                          disabled={busy}
                          onClick={() => {
                            if (confirmRemove !== member.id) {
                              setConfirmRemove(member.id);
                              return;
                            }
                            setConfirmRemove(null);
                            void run(async () => {
                              await organizationsApi.removeMember(member.id);
                              return `${member.name} foi removido(a) da organização.`;
                            });
                          }}
                        >
                          {confirmRemove === member.id ? 'Confirmar remoção' : 'Remover'}{' '}
                          <span className="visually-hidden">{member.name}</span>
                        </button>
                      )}
                    </div>
                  ) : (
                    <span className="org-role">{ROLE_LABELS[member.role]}</span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      ) : null}
    </div>
  );
}
