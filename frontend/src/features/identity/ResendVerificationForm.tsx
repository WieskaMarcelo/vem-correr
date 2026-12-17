import { useState, type SubmitEvent } from 'react';
import { ApiError, GENERIC_ERROR_MESSAGE } from '../../shared/api/http';
import { Alert } from '../../shared/ui/Alert';
import { TextField } from '../../shared/ui/TextField';
import { useFocusOnChange } from '../../shared/ui/useFocusOnChange';
import { identityApi } from './api';

/** Pede um novo link de confirmação (RF-01). A resposta é sempre a mesma. */
export function ResendVerificationForm({ initialEmail = '' }: { initialEmail?: string }) {
  const [email, setEmail] = useState(initialEmail);
  const [result, setResult] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const resultRef = useFocusOnChange<HTMLDivElement>(result);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!email.trim() || submitting) return;
    setSubmitting(true);
    try {
      setResult({ tone: 'success', text: await identityApi.resendVerification(email) });
    } catch (error) {
      setResult({
        tone: 'error',
        text: error instanceof ApiError ? error.message : GENERIC_ERROR_MESSAGE,
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
      {result ? (
        <Alert tone={result.tone} ref={resultRef}>
          {result.text}
        </Alert>
      ) : null}
      <TextField
        label="E-mail da conta"
        name="email"
        type="email"
        autoComplete="email"
        value={email}
        onChange={(event) => {
          setEmail(event.target.value);
        }}
        required
      />
      <button type="submit" className="button button-secondary" disabled={submitting}>
        {submitting ? 'Enviando…' : 'Enviar novo link'}
      </button>
    </form>
  );
}
