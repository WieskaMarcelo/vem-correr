import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { usePageTitle } from '../../shared/ui/usePageTitle';
import { organizationsApi, type AuditEvent, type Organization } from './api';

type Load =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'no-organization' }
  | { status: 'not-allowed'; organization: Organization }
  | { status: 'ready'; organization: Organization; events: AuditEvent[] };

/** Texto de cada ação gravada pelo backend (RF-15). */
const ACTION_LABELS: Record<string, string> = {
  organization_created: 'Criou a organização',
  invitation_created: 'Enviou um convite',
  invitation_accepted: 'Aceitou um convite',
  invitation_cancelled: 'Cancelou um convite',
  member_role_changed: 'Mudou o papel de um membro',
  member_removed: 'Removeu um membro',
  member_left: 'Saiu da organização',
};

const WHEN = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

async function loadEvents(): Promise<Load> {
  const mine = await organizationsApi.listMine();
  const active = mine.organizations.find((o) => o.id === mine.activeOrganizationId);
  if (!active) return { status: 'no-organization' };
  if (active.role !== 'owner') return { status: 'not-allowed', organization: active };
  return {
    status: 'ready',
    organization: active,
    events: await organizationsApi.listAuditEvents(),
  };
}

/**
 * Log de auditoria da organização em uso (RF-15). Só o Owner vê (RF-10). Mostra quem, o
 * quê e quando; o IP fica gravado no servidor, mas não aparece aqui (minimização).
 */
export function AuditPage() {
  usePageTitle('Auditoria');
  const [load, setLoad] = useState<Load>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    loadEvents().then(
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

  return (
    <div className="container page narrow">
      <h1>Auditoria</h1>
      {load.status === 'loading' ? <p role="status">Carregando eventos…</p> : null}
      {load.status === 'error' ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {load.status === 'no-organization' ? (
        <p className="note">
          Escolha ou crie uma organização em <Link to="/organizacoes">Minhas organizações</Link>.
        </p>
      ) : null}
      {load.status === 'not-allowed' ? (
        <p className="note">
          A auditoria de {load.organization.name} fica só com a pessoa responsável (Owner).
        </p>
      ) : null}
      {load.status === 'ready' ? (
        <>
          <p className="lead-small">
            Organização em uso: <strong>{load.organization.name}</strong>. Os 100 eventos mais
            recentes, do mais novo ao mais antigo.
          </p>
          {load.events.length === 0 ? (
            <p>Nenhum evento ainda.</p>
          ) : (
            <table className="audit-table">
              <caption className="visually-hidden">Eventos de {load.organization.name}</caption>
              <thead>
                <tr>
                  <th scope="col">Quando</th>
                  <th scope="col">Quem</th>
                  <th scope="col">O quê</th>
                </tr>
              </thead>
              <tbody>
                {load.events.map((event) => (
                  <tr key={event.id}>
                    <td>
                      <time dateTime={event.occurredAt}>
                        {WHEN.format(new Date(event.occurredAt))}
                      </time>
                    </td>
                    <td>{event.actorName ?? 'Conta excluída ou sistema'}</td>
                    <td>{ACTION_LABELS[event.action] ?? `Outra ação (${event.action})`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      ) : null}
    </div>
  );
}
