import { useState, type SubmitEvent } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { TextField } from '../../../shared/ui/TextField';
import { useFocusOnChange } from '../../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { identityApi } from '../api';
import { ResendVerificationForm } from '../ResendVerificationForm';
import { useSession } from '../session';

function describeWait(seconds: number): string {
  if (seconds < 60) return `${String(seconds)} segundos`;
  const minutes = Math.ceil(seconds / 60);
  return minutes === 1 ? '1 minuto' : `${String(minutes)} minutos`;
}

function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return GENERIC_ERROR_MESSAGE;
  if (error.code === 'too_many_requests') return error.message;
  if (error.code === 'too_many_login_attempts' && error.retryAfterSeconds) {
    return `Muitas tentativas sem sucesso. Por segurança, tente de novo em ${describeWait(error.retryAfterSeconds)}.`;
  }
  return error.message;
}

/** Volta só para caminhos internos: evita redirecionamento aberto para outro site. */
function safeDestination(state: unknown): string {
  const from =
    typeof state === 'object' && state !== null ? (state as { from?: unknown }).from : null;
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//')
    ? from
    : '/conta';
}

export function LoginPage() {
  usePageTitle('Entrar');
  const { session, signedIn } = useSession();
  const location = useLocation();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [notVerified, setNotVerified] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const destination = safeDestination(location.state);

  if (session.status === 'authenticated' && !submitting) {
    return <Navigate to={destination} replace />;
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setError(null);
    setNotVerified(false);
    if (!email.trim() || !password) {
      setError('Informe e-mail e senha.');
      return;
    }
    setSubmitting(true);
    try {
      const user = await identityApi.login(email, password);
      signedIn(user);
      void navigate(destination, { replace: true });
    } catch (caught) {
      setPassword('');
      setNotVerified(caught instanceof ApiError && caught.code === 'email_not_verified');
      setError(errorMessage(caught));
      setSubmitting(false);
    }
  }

  return (
    <div className="container page narrow">
      <h1>Entrar</h1>
      <p className="lead-small">
        Ainda não tem conta? <Link to="/cadastro">Criar conta</Link>
      </p>
      {error ? (
        <Alert tone="error" ref={errorRef}>
          {error}
        </Alert>
      ) : null}
      <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <TextField
          label="E-mail"
          name="email"
          type="email"
          autoComplete="username"
          inputMode="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value);
          }}
          required
        />
        <TextField
          label="Senha"
          name="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          required
        />
        <button type="submit" className="button button-primary" disabled={submitting}>
          {submitting ? 'Entrando…' : 'Entrar'}
        </button>
        <Link to="/esqueci-senha">Esqueci minha senha</Link>
      </form>
      {notVerified ? (
        <section aria-labelledby="reenviar-titulo" className="subsection">
          <h2 id="reenviar-titulo">Não recebeu o e-mail de confirmação?</h2>
          <ResendVerificationForm initialEmail={email} />
        </section>
      ) : null}
    </div>
  );
}
