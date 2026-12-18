import { useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { TextField } from '../../../shared/ui/TextField';
import { useFocusOnChange } from '../../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { identityApi } from '../api';

/** RF-03: pede o link de redefinição. A resposta não revela se o e-mail tem conta (CA-03). */
export function ForgotPasswordPage() {
  usePageTitle('Esqueci minha senha');
  const [email, setEmail] = useState('');
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const doneRef = useFocusOnChange<HTMLDivElement>(done);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setError(null);
    if (!email.trim()) {
      setFieldError('Informe o e-mail da sua conta.');
      return;
    }
    setFieldError(null);
    setSubmitting(true);
    try {
      setDone(await identityApi.requestPasswordReset(email));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : GENERIC_ERROR_MESSAGE);
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <div className="container page narrow">
        <h1>Confira seu e-mail</h1>
        <Alert tone="success" ref={doneRef}>
          {done}
        </Alert>
        <p>
          Não chegou? Veja a caixa de spam ou peça de novo em alguns minutos. Lembrou a senha?{' '}
          <Link to="/entrar">Entrar</Link>
        </p>
      </div>
    );
  }

  return (
    <div className="container page narrow">
      <h1>Esqueci minha senha</h1>
      <p className="lead-small">
        Informe o e-mail da sua conta e enviaremos um link para você criar uma nova senha.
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
          autoComplete="email"
          inputMode="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value);
          }}
          error={fieldError}
          required
        />
        <button type="submit" className="button button-primary" disabled={submitting}>
          {submitting ? 'Enviando…' : 'Enviar link'}
        </button>
      </form>
      <p>
        <Link to="/entrar">Voltar para o login</Link>
      </p>
    </div>
  );
}
