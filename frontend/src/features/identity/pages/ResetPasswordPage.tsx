import { useEffect, useState, type SubmitEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { TextField } from '../../../shared/ui/TextField';
import { useFocusOnChange } from '../../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { identityApi } from '../api';
import { useSession } from '../session';

const PASSWORD_CODES = new Set(['weak_password', 'breached_password']);
const TOKEN_CODES = new Set(['invalid_password_reset_token', 'expired_password_reset_token']);

/**
 * Destino do link de redefinição (/redefinir-senha?token=...). Como na confirmação
 * de e-mail, o token sai da barra de endereço assim que é lido.
 */
export function ResetPasswordPage() {
  usePageTitle('Criar nova senha');
  const [searchParams] = useSearchParams();
  const [token] = useState(() => searchParams.get('token'));
  const { signedOutEverywhere } = useSession();
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{ password?: string; confirmation?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [linkProblem, setLinkProblem] = useState<string | null>(
    token ? null : 'Link de redefinição inválido.',
  );
  const [done, setDone] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const errorRef = useFocusOnChange<HTMLDivElement>(error);
  const doneRef = useFocusOnChange<HTMLDivElement>(done);
  const linkRef = useFocusOnChange<HTMLDivElement>(linkProblem);

  useEffect(() => {
    if (token) window.history.replaceState(window.history.state, '', window.location.pathname);
  }, [token]);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || submitting) return;
    setError(null);
    const errors: { password?: string; confirmation?: string } = {};
    if (!password) errors.password = 'Crie uma nova senha.';
    if (password && confirmation !== password) errors.confirmation = 'As senhas não são iguais.';
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      setError('Revise os campos destacados.');
      return;
    }
    setSubmitting(true);
    try {
      const message = await identityApi.resetPassword(token, password);
      setPassword('');
      setConfirmation('');
      // Todas as sessões foram encerradas no servidor, inclusive a deste navegador.
      signedOutEverywhere();
      setDone(message);
    } catch (caught) {
      if (caught instanceof ApiError && PASSWORD_CODES.has(caught.code)) {
        setFieldErrors({ password: caught.message });
        setError('Revise os campos destacados.');
      } else if (caught instanceof ApiError && TOKEN_CODES.has(caught.code)) {
        setLinkProblem(caught.message);
      } else {
        setError(caught instanceof ApiError ? caught.message : GENERIC_ERROR_MESSAGE);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <div className="container page narrow">
        <h1>Senha alterada</h1>
        <Alert tone="success" ref={doneRef}>
          {done}
        </Alert>
        <Link to="/entrar" className="button button-primary">
          Entrar
        </Link>
      </div>
    );
  }

  if (linkProblem) {
    return (
      <div className="container page narrow">
        <h1>Criar nova senha</h1>
        <Alert tone="error" ref={linkRef}>
          {linkProblem}
        </Alert>
        <Link to="/esqueci-senha" className="button button-primary">
          Pedir um novo link
        </Link>
      </div>
    );
  }

  return (
    <div className="container page narrow">
      <h1>Criar nova senha</h1>
      <p className="lead-small">
        Depois da troca, encerramos todas as sessões abertas e você entra de novo.
      </p>
      {error ? (
        <Alert tone="error" ref={errorRef}>
          {error}
        </Alert>
      ) : null}
      <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <TextField
          label="Nova senha"
          name="password"
          type={showPassword ? 'text' : 'password'}
          autoComplete="new-password"
          hint="Mínimo de 10 caracteres. Uma frase com algumas palavras é fácil de lembrar e difícil de adivinhar."
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          error={fieldErrors.password ?? null}
          required
        />
        <TextField
          label="Repita a nova senha"
          name="confirmation"
          type={showPassword ? 'text' : 'password'}
          autoComplete="new-password"
          value={confirmation}
          onChange={(event) => {
            setConfirmation(event.target.value);
          }}
          error={fieldErrors.confirmation ?? null}
          required
        />
        <label className="checkbox">
          <input
            type="checkbox"
            checked={showPassword}
            onChange={(event) => {
              setShowPassword(event.target.checked);
            }}
          />
          Mostrar senhas
        </label>
        <button type="submit" className="button button-primary" disabled={submitting}>
          {submitting ? 'Salvando…' : 'Salvar nova senha'}
        </button>
      </form>
    </div>
  );
}
