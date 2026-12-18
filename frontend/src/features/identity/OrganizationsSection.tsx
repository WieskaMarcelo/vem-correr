import { useEffect, useId, useState, type SubmitEvent } from 'react';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { TextField } from '../../shared/ui/TextField';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { identityApi, type Organization, type Role } from './api';

export const ROLE_LABELS: Record<Role, string> = {
  owner: 'Owner',
  coach: 'Treinador',
  athlete: 'Atleta',
};

type Load =
  { status: 'loading' } | { status: 'error' } | { status: 'ready'; items: Organization[] };

/**
 * RF-06: lista as organizações da pessoa e cria uma nova, da qual ela vira Owner.
 * O nome segue a regra do servidor (2 a 120 caracteres); a checagem aqui só evita
 * uma ida ao servidor com o campo vazio.
 */
export function OrganizationsSection() {
  const headingId = useId();
  const [load, setLoad] = useState<Load>({ status: 'loading' });
  const [name, setName] = useState('');
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const createdRef = useFocusOnChange<HTMLDivElement>(created);

  useEffect(() => {
    let active = true;
    identityApi.myOrganizations().then(
      (items) => {
        if (active) setLoad({ status: 'ready', items });
      },
      () => {
        if (active) setLoad({ status: 'error' });
      },
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setError(null);
    setCreated(null);
    if (!name.trim()) {
      setFieldError('Informe o nome da organização.');
      return;
    }
    setFieldError(null);
    setSubmitting(true);
    try {
      const organization = await identityApi.createOrganization(name);
      setLoad((current) => ({
        status: 'ready',
        items: [...(current.status === 'ready' ? current.items : []), organization].sort((a, b) =>
          a.name.localeCompare(b.name, 'pt-BR'),
        ),
      }));
      setName('');
      setCreated(`Organização "${organization.name}" criada. Você é o Owner.`);
    } catch (caught) {
      if (caught instanceof ApiError && caught.code === 'invalid_organization_name') {
        setFieldError(caught.message);
      } else {
        setError(caught instanceof ApiError ? caught.message : GENERIC_ERROR_MESSAGE);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="subsection" aria-labelledby={headingId}>
      <h2 id={headingId}>Suas organizações</h2>
      {load.status === 'loading' ? <p>Carregando…</p> : null}
      {load.status === 'error' ? (
        <Alert tone="error">
          Não foi possível carregar suas organizações. {GENERIC_ERROR_MESSAGE}
        </Alert>
      ) : null}
      {load.status === 'ready' && load.items.length === 0 ? (
        <p>
          Você ainda não participa de nenhuma organização. Crie a sua abaixo, ou aguarde o convite
          de uma assessoria.
        </p>
      ) : null}
      {load.status === 'ready' && load.items.length > 0 ? (
        <ul className="org-list" aria-labelledby={headingId}>
          {load.items.map((org) => (
            <li key={org.id}>
              <span className="org-name">{org.name}</span>
              <span className="org-role">{ROLE_LABELS[org.role]}</span>
            </li>
          ))}
        </ul>
      ) : null}

      <h3>Criar organização</h3>
      <p className="lead-small">
        Uma assessoria, equipe ou o seu trabalho como treinador autônomo. Você será o Owner.
      </p>
      {created ? (
        <Alert tone="success" ref={createdRef}>
          {created}
        </Alert>
      ) : null}
      {error ? (
        <Alert tone="error" ref={errorRef}>
          {error}
        </Alert>
      ) : null}
      <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <TextField
          label="Nome da organização"
          name="organization-name"
          autoComplete="organization"
          maxLength={120}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
          error={fieldError}
          required
        />
        <button type="submit" className="button button-primary" disabled={submitting}>
          {submitting ? 'Criando…' : 'Criar organização'}
        </button>
      </form>
    </section>
  );
}
