import {
  createContext,
  use,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { identityApi, type User } from './api';

/**
 * Estado da sessão no navegador. O cookie é HttpOnly, então o front-end não sabe
 * se há sessão: pergunta ao servidor (GET /me) ao abrir o site. A autorização de
 * verdade continua no servidor a cada requisição (ADR-0003); isto aqui só decide
 * o que mostrar.
 */
export type SessionState =
  | { status: 'loading' }
  | { status: 'anonymous'; signedOut?: boolean }
  | { status: 'authenticated'; user: User }
  | { status: 'error' };

interface SessionContextValue {
  session: SessionState;
  signedIn: (user: User) => void;
  /** Encerra a sessão no servidor e marca que a saída foi voluntária. */
  signOut: () => Promise<void>;
  /** A senha foi trocada e o servidor encerrou todas as sessões (RF-04). */
  signedOutEverywhere: () => void;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<SessionState>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    identityApi.currentUser().then(
      (user) => {
        if (active) setSession(user ? { status: 'authenticated', user } : { status: 'anonymous' });
      },
      () => {
        if (active) setSession({ status: 'error' });
      },
    );
    return () => {
      active = false;
    };
  }, []);

  const signedIn = useCallback((user: User) => {
    setSession({ status: 'authenticated', user });
  }, []);

  const signOut = useCallback(async () => {
    await identityApi.logout();
    setSession({ status: 'anonymous', signedOut: true });
  }, []);

  const signedOutEverywhere = useCallback(() => {
    setSession({ status: 'anonymous' });
  }, []);

  const value = useMemo(
    () => ({ session, signedIn, signOut, signedOutEverywhere }),
    [session, signedIn, signOut, signedOutEverywhere],
  );
  return <SessionContext value={value}>{children}</SessionContext>;
}

export function useSession(): SessionContextValue {
  const value = use(SessionContext);
  if (!value) throw new Error('useSession precisa estar dentro de SessionProvider.');
  return value;
}
