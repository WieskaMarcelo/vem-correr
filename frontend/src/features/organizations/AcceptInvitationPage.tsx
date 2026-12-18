import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../shared/ui/usePageTitle';
import { useSession } from '../identity/session';
import { organizationsApi, ROLE_LABELS, type Organization } from './api';

/**
 * Destino do link do convite (/convite?token=...), RF-08.
 * Quem não está logado entra (ou cria a conta) e volta para cá com o mesmo link.
 * O aceite é um clique explícito; depois dele o token sai da barra de endereço.
 */
export function AcceptInvitationPage() {
  usePageTitle('Convite');
  const { session } = useSession();
  const [searchParams] = useSearchParams();
  const [token] = useState(() => searchParams.get('token'));
  const [joined, setJoined] = useState<Organization | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const joinedRef = useFocusOnChange<HTMLDivElement>(joined?.id ?? null);

  if (!token) {
    return (
      <div className="container page narrow">
        <h1>Convite</h1>
        <Alert tone="error">
          Link de convite inválido. Abra o link completo que chegou no seu e-mail.
        </Alert>
      </div>
    );
  }

  async function handleAccept(raw: string) {
    setBusy(true);
    setError(null);
    try {
      const organization = await organizationsApi.acceptInvitation(raw);
      window.history.replaceState(window.history.state, '', window.location.pathname);
      setJoined(organization);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : GENERIC_ERROR_MESSAGE);
    } finally {
      setBusy(false);
    }
  }

  const returnTo = `/convite?token=${encodeURIComponent(token)}`;

  return (
    <div className="container page narrow">
      <h1>Convite</h1>
      {session.status === 'loading' ? <p role="status">Carregando…</p> : null}
      {session.status === 'error' ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {session.status === 'anonymous' ? (
        <>
          <p>
            Você foi convidado(a) para uma organização no Vem Correr. Para aceitar, entre com a
            conta do e-mail que recebeu o convite.
          </p>
          <p>
            <Link to="/entrar" state={{ from: returnTo }} className="button button-primary">
              Entrar e aceitar
            </Link>
          </p>
          <p>
            Ainda não tem conta? <Link to="/cadastro">Crie sua conta</Link> com esse e-mail,
            confirme pelo link que vamos enviar e depois abra de novo o link do convite.
          </p>
        </>
      ) : null}
      {session.status === 'authenticated' && joined ? (
        <>
          <Alert tone="success" ref={joinedRef}>
            Pronto! Você agora faz parte de {joined.name} como {ROLE_LABELS[joined.role]}.
          </Alert>
          <Link to="/organizacoes" className="button button-primary">
            Ir para Minhas organizações
          </Link>
        </>
      ) : null}
      {session.status === 'authenticated' && !joined ? (
        <>
          <p>
            Você entrou como <strong>{session.user.email}</strong>. Ao aceitar, a organização do
            convite passa a ser a que está em uso.
          </p>
          {error ? (
            <Alert tone="error" ref={errorRef}>
              {error}
            </Alert>
          ) : null}
          <button
            type="button"
            className="button button-primary"
            disabled={busy}
            onClick={() => void handleAccept(token)}
          >
            {busy ? 'Aceitando…' : 'Aceitar convite'}
          </button>
        </>
      ) : null}
    </div>
  );
}
