import { forwardRef, type ReactNode } from 'react';

type Props = { tone: 'success' | 'error' | 'info'; children: ReactNode };

/**
 * Mensagem de resultado. Recebe foco (tabIndex -1) para que quem usa teclado ou
 * leitor de tela saiba do resultado sem procurar na página.
 */
export const Alert = forwardRef<HTMLDivElement, Props>(function Alert({ tone, children }, ref) {
  return (
    <div
      ref={ref}
      tabIndex={-1}
      className={`alert alert-${tone}`}
      role={tone === 'error' ? 'alert' : 'status'}
    >
      {children}
    </div>
  );
});
