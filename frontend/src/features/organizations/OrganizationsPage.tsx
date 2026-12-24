import { useCallback, useEffect, useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { TextField } from '../../shared/ui/TextField';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../shared/ui/usePageTitle';
import { invitableRoles, organizationsApi, ROLE_LABELS, type MyOrganizations } from './api';

type Load =
  { status: 'loading' } | { status: 'error' } | { status: 'ready'; data: MyOrganizations };

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR_MESSAGE;
}

/**
 * Minhas organizações: lista os vínculos com o papel, troca a organização ativa sem
 * novo login (RF-07) e cria uma nova, da qual a pessoa vira a responsável (RF-06).
 */
export function OrganizationsPage() {
  usePageTitle('Minhas organizações');
  const [load, setLoad] = useState<Load>({ status: 'loading' });
  const [name, setName] = useState('');
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Sair pede um segundo clique: o vínculo some e só volta com novo convite.
  const [confirmLeave, setConfirmLeave] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const noticeRef = useFocusOnChange<HTMLDivElement>(notice);

  const refresh = useCallback(async () => {
    try {
      setLoad({ status: 'ready', data: await organizationsApi.listMine() });
    } catch {
      setLoad({ status: 'error' });
    }
  }, []);

  useEffect(() => {
    let active = true;
    organizationsApi.listMine().then(
      (data) => {
        if (active) setLoad({ status: 'ready', data });
      },
      () => {
        if (active) setLoad({ status: 'error' });
      },
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleCreate(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    setNotice(null);
    if (name.trim().length < 2) {
      setFieldError('Informe um nome com pelo menos 2 caracteres.');
      return;
    }
    setFieldError(null);
    setBusy(true);
    try {
      const created = await organizationsApi.create(name);
      setName('');
      await refresh();
      setNotice(`${created.name} foi criada. Você é a pessoa responsável por ela.`);
    } catch (caught) {
      if (caught instanceof ApiError && caught.code === 'invalid_organization_name') {
        setFieldError(caught.message);
      } else {
        setError(messageOf(caught));
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleSwitch(organizationId: string) {
    if (busy) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const active = await organizationsApi.switchActive(organizationId);
      await refresh();
      setNotice(`Agora você está usando ${active.name}.`);
    } catch (caught) {
      setError(messageOf(caught));
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function handleLeave(name: string) {
    if (busy) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    setConfirmLeave(false);
    try {
      await organizationsApi.leaveActive();
      await refresh();
      setNotice(`Você saiu de ${name}.`);
    } catch (caught) {
      setError(messageOf(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container page narrow">
      <h1>Minhas organizações</h1>
      <p className="lead-small">
        Cada assessoria é uma organização. Os dados de uma nunca aparecem para outra.
      </p>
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

      {load.status === 'loading' ? <p role="status">Carregando organizações…</p> : null}
      {load.status === 'error' ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {load.status === 'ready' && load.data.organizations.length === 0 ? (
        <p className="note">
          Você ainda não faz parte de nenhuma organização. Crie a da sua assessoria abaixo.
        </p>
      ) : null}
      {load.status === 'ready' && load.data.organizations.length > 0 ? (
        <ul className="org-list" aria-label="Organizações">
          {load.data.organizations.map((org) => {
            const active = org.id === load.data.activeOrganizationId;
            return (
              <li key={org.id} className={active ? 'org-item org-item-active' : 'org-item'}>
                <div>
                  <p className="org-name">{org.name}</p>
                  <p className="org-role">{ROLE_LABELS[org.role]}</p>
                </div>
                {active ? (
                  <div className="org-actions">
                    <span className="org-badge">Em uso</span>
                    {invitableRoles(org.role).length > 0 ? (
                      <>
                        <Link to="/convites">Convidar pessoas</Link>
                        <Link to="/membros">Ver membros</Link>
                      </>
                    ) : null}
                    {org.role === 'owner' ? <Link to="/auditoria">Ver auditoria</Link> : null}
                    <button
                      type="button"
                      className="link-button"
                      disabled={busy}
                      onClick={() => {
                        if (confirmLeave) void handleLeave(org.name);
                        else setConfirmLeave(true);
                      }}
                    >
                      {confirmLeave ? 'Confirmar saída' : 'Sair'}{' '}
                      <span className="visually-hidden">de {org.name}</span>
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    className="button button-secondary"
                    disabled={busy}
                    onClick={() => void handleSwitch(org.id)}
                  >
                    Usar <span className="visually-hidden">{org.name}</span>
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      ) : null}

      <h2>Criar organização</h2>
      <form className="form" onSubmit={(event) => void handleCreate(event)} noValidate>
        <TextField
          label="Nome da organização"
          name="organization-name"
          hint="Por exemplo, o nome da sua assessoria. De 2 a 120 caracteres."
          maxLength={120}
          autoComplete="organization"
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
          error={fieldError}
          required
        />
        <button type="submit" className="button button-primary" disabled={busy}>
          {busy ? 'Salvando…' : 'Criar organização'}
        </button>
      </form>
    </div>
  );
}
