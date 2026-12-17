import { useEffect } from 'react';

/** Cada página tem um título próprio (WCAG 2.4.2), lido ao trocar de rota. */
export function usePageTitle(title: string) {
  useEffect(() => {
    document.title = `${title} · Vem Correr`;
  }, [title]);
}
