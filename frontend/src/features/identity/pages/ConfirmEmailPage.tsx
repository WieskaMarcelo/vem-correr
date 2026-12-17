import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { identityApi } from '../api';
import { ResendVerificationForm } from '../ResendVerificationForm';

type State =
  | { status: 'confirming' }
  | { status: 'confirmed'; message: string }
  | { status: 'failed'; message: string; canResend: boolean };

/**
 * Destino do link enviado por e-mail (/confirmar-email?token=...).
 * O token é lido uma vez e apagado da barra de endereço, para não ficar no
 * histórico do navegador nem vazar em cabeçalho Referer.
 */
export function ConfirmEmailPage() {
  usePageTitle('Confirmar e-mail');
  const [searchParams] = useSearchParams();
  const [token] = useState(() => searchParams.get('token'));
  const [state, setState] = useState<State>(() =>
    token
      ? { status: 'confirming' }
      : { status: 'failed', message: 'Link de confirmação inválido.', canResend: true },
  );
  // Em desenvolvimento o React monta os efeitos duas vezes (StrictMode); o token só vale uma.
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    window.history.replaceState(window.history.state, '', window.location.pathname);
    identityApi.confirmEmail(token).then(
      (message) => {
        setState({ status: 'confirmed', message });
      },
      (error: unknown) => {
        const isTokenError = error instanceof ApiError && error.status === 400;
        setState({
          status: 'failed',
          message: error instanceof ApiError ? error.message : GENERIC_ERROR_MESSAGE,
          canResend: isTokenError,
        });
      },
    );
  }, [token]);

  return (
    <div className="container page narrow">
      <h1>Confirmar e-mail</h1>
      {state.status === 'confirming' ? <p role="status">Confirmando seu e-mail…</p> : null}
      {state.status === 'confirmed' ? (
        <>
          <Alert tone="success">{state.message}</Alert>
          <Link to="/entrar" className="button button-primary">
            Entrar
          </Link>
        </>
      ) : null}
      {state.status === 'failed' ? (
        <>
          <Alert tone="error">{state.message}</Alert>
          {state.canResend ? (
            <>
              <h2>Pedir um novo link</h2>
              <ResendVerificationForm />
            </>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
