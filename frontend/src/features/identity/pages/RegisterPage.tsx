import { useEffect, useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../../shared/api/http';
import { Alert } from '../../../shared/ui/Alert';
import { TextField } from '../../../shared/ui/TextField';
import { useFocusOnChange } from '../../../shared/ui/useFocusOnChange';
import { usePageTitle } from '../../../shared/ui/usePageTitle';
import { identityApi, type LegalDocuments } from '../api';

type Field = 'name' | 'email' | 'password' | 'consents';
type FieldErrors = Partial<Record<Field, string>>;

// Códigos estáveis do backend -> campo onde o erro aparece.
const FIELD_BY_CODE: Record<string, Field> = {
  invalid_name: 'name',
  invalid_email: 'email',
  weak_password: 'password',
  breached_password: 'password',
  consent_required: 'consents',
};

function validate(name: string, email: string, password: string, accepted: boolean): FieldErrors {
  const errors: FieldErrors = {};
  if (!name.trim()) errors.name = 'Informe seu nome.';
  if (!email.trim()) errors.email = 'Informe seu e-mail.';
  if (!password) errors.password = 'Crie uma senha.';
  if (!accepted)
    errors.consents = 'Para criar a conta, aceite os Termos de Uso e a Política de Privacidade.';
  return errors;
}

export function RegisterPage() {
  usePageTitle('Criar conta');
  const [legal, setLegal] = useState<LegalDocuments | null>(null);
  const [legalFailed, setLegalFailed] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const formErrorRef = useFocusOnChange<HTMLDivElement>(formError);
  const doneRef = useFocusOnChange<HTMLDivElement>(done);

  useEffect(() => {
    let active = true;
    identityApi.legalDocuments().then(
      (documents) => {
        if (active) setLegal(documents);
      },
      () => {
        if (active) setLegalFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!legal || submitting) return;
    const errors = validate(name, email, password, accepted);
    setFieldErrors(errors);
    setFormError(null);
    if (Object.keys(errors).length > 0) {
      setFormError('Revise os campos destacados.');
      return;
    }
    setSubmitting(true);
    try {
      const message = await identityApi.register({
        name,
        email,
        password,
        accepted_terms_version: legal.terms_of_use,
        accepted_privacy_version: legal.privacy_policy,
      });
      setPassword('');
      setDone(message);
    } catch (error) {
      const field = error instanceof ApiError ? FIELD_BY_CODE[error.code] : undefined;
      if (error instanceof ApiError && field) {
        setFieldErrors({ [field]: error.message });
        setFormError('Revise os campos destacados.');
      } else {
        setFormError(error instanceof ApiError ? error.message : GENERIC_ERROR_MESSAGE);
      }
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
          O link vale por 24 horas. Depois de confirmar, é só <Link to="/entrar">entrar</Link>.
        </p>
      </div>
    );
  }

  return (
    <div className="container page narrow">
      <h1>Criar conta</h1>
      <p className="lead-small">
        Já tem conta? <Link to="/entrar">Entrar</Link>
      </p>
      {legalFailed ? <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert> : null}
      {formError ? (
        <Alert tone="error" ref={formErrorRef}>
          {formError}
        </Alert>
      ) : null}
      <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <TextField
          label="Nome"
          name="name"
          autoComplete="name"
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
          error={fieldErrors.name ?? null}
          required
        />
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
          error={fieldErrors.email ?? null}
          required
        />
        <TextField
          label="Senha"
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
        <label className="checkbox">
          <input
            type="checkbox"
            checked={showPassword}
            onChange={(event) => {
              setShowPassword(event.target.checked);
            }}
          />
          Mostrar senha
        </label>
        <fieldset
          className="consents"
          aria-describedby={fieldErrors.consents ? 'erro-consentimento' : undefined}
        >
          <legend>Consentimento</legend>
          <label className="checkbox">
            <input
              type="checkbox"
              name="consents"
              checked={accepted}
              aria-invalid={fieldErrors.consents ? true : undefined}
              onChange={(event) => {
                setAccepted(event.target.checked);
              }}
            />
            Li e aceito os Termos de Uso e a Política de Privacidade.
          </label>
          {legal ? (
            <p className="field-hint">
              Versões vigentes: Termos de Uso {legal.terms_of_use}, Política de Privacidade{' '}
              {legal.privacy_policy}.
            </p>
          ) : null}
          {fieldErrors.consents ? (
            <p className="field-error" id="erro-consentimento">
              {fieldErrors.consents}
            </p>
          ) : null}
        </fieldset>
        <button type="submit" className="button button-primary" disabled={!legal || submitting}>
          {submitting ? 'Criando conta…' : 'Criar conta'}
        </button>
      </form>
    </div>
  );
}
