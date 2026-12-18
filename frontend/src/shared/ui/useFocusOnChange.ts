import { useEffect, useRef } from 'react';

/** Move o foco para o elemento sempre que `value` muda para algo verdadeiro. */
export function useFocusOnChange<T extends HTMLElement>(value: unknown) {
  const ref = useRef<T>(null);
  useEffect(() => {
    if (value) ref.current?.focus();
  }, [value]);
  return ref;
}
