import { useId, type InputHTMLAttributes } from 'react';

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'id' | 'aria-invalid'> & {
  label: string;
  hint?: string;
  error?: string | null;
};

/**
 * Campo de texto acessível (RNF-12): rótulo visível ligado ao input, dica e erro
 * anunciados por leitores de tela via aria-describedby, e aria-invalid quando há erro.
 */
export function TextField({ label, hint, error, ...inputProps }: Props) {
  const id = useId();
  const hintId = hint ? `${id}-dica` : null;
  const errorId = error ? `${id}-erro` : null;
  const describedBy = [hintId, errorId].filter(Boolean).join(' ') || undefined;

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint ? (
        <p className="field-hint" id={hintId ?? undefined}>
          {hint}
        </p>
      ) : null}
      <input
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        {...inputProps}
      />
      {error ? (
        <p className="field-error" id={errorId ?? undefined}>
          {error}
        </p>
      ) : null}
    </div>
  );
}
