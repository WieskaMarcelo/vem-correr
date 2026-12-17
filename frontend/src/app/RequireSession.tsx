import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import { useSession } from '../features/identity/session';
import { Alert } from '../shared/ui/Alert';
import { GENERIC_ERROR_MESSAGE } from '../shared/api/http';

/** Só deixa entrar quem tem sessão; os demais vão para o login e voltam depois. */
export function RequireSession({ children }: { children: ReactNode }) {
  const { session } = useSession();
  const location = useLocation();

  if (session.status === 'loading') {
    return (
      <p className="container page" role="status">
        Carregando…
      </p>
    );
  }
  if (session.status === 'error') {
    return (
      <div className="container page">
        <Alert tone="error">{GENERIC_ERROR_MESSAGE}</Alert>
      </div>
    );
  }
  if (session.status === 'anonymous') {
    // Quem acabou de sair volta para o início; quem chegou sem sessão vai para o login.
    if (session.signedOut) return <Navigate to="/" replace />;
    return <Navigate to="/entrar" replace state={{ from: location.pathname }} />;
  }
  return children;
}
