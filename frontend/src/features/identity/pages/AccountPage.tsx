import { useState } from 'react';
import { Link } from 'react-router';
import { GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { useFocusOnChange } from '../../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { useSession } from '../session';

export function AccountPage() {
  usePageTitle('Minha conta');
  const { session, signOut } = useSession();
  const [error, setError] = useState<string | null>(null);
  const [leaving, setLeaving] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);

  if (session.status !== 'authenticated') return null;
  const { user } = session;

  async function handleSignOut() {
    setLeaving(true);
    setError(null);
    try {
      // A rota protegida percebe a saída voluntária e leva para a página inicial.
      await signOut();
    } catch {
      setError(GENERIC_ERROR_MESSAGE);
      setLeaving(false);
    }
  }

  return (
    <div className="container page narrow">
      <h1>Olá, {user.name}</h1>
      {error ? (
        <Alert tone="error" ref={errorRef}>
          {error}
        </Alert>
      ) : null}
      <dl className="details">
        <div>
          <dt>Nome</dt>
          <dd>{user.name}</dd>
        </div>
        <div>
          <dt>E-mail</dt>
          <dd>{user.email}</dd>
        </div>
      </dl>
      <p className="note">
        Sua conta está ativa. Crie ou escolha a sua assessoria em{' '}
        <Link to="/organizacoes">Minhas organizações</Link>. Atletas e treinos chegam nas próximas
        etapas.
      </p>
      <button
        type="button"
        className="button button-secondary"
        onClick={() => void handleSignOut()}
        disabled={leaving}
      >
        {leaving ? 'Saindo…' : 'Sair'}
      </button>
    </div>
  );
}
