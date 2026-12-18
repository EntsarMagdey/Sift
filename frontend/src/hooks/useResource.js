import { useEffect, useRef, useState } from "react";

const LIMIT = 80;
const cache = new Map();

function remember(key, data) {
  cache.delete(key);
  cache.set(key, data);
  if (cache.size > LIMIT) cache.delete(cache.keys().next().value);
}

/**
 * Loads data for a key and remembers it, so going back is instant and nothing is asked for twice.
 * A request that is no longer needed is cancelled. While a new key loads, the previous data stays
 * available and `stale` is true. A null key loads nothing.
 */
export function useResource(key, load) {
  const [state, setState] = useState({ key: null, data: undefined, error: null });
  const [attempt, setAttempt] = useState(0);
  const latest = useRef(load);

  useEffect(() => {
    latest.current = load;
  });

  // Already loaded earlier: show it in this very render.
  if (key !== null && state.key !== key && cache.has(key)) setState({ key, data: cache.get(key), error: null });

  useEffect(() => {
    if (key === null || cache.has(key)) return undefined;
    const controller = new AbortController();
    latest.current(controller.signal).then(
      (fetched) => {
        // Another component may have asked for the same key at the same time and been answered first.
        // Its copy is kept, so everyone holds one object and nothing built from it is built again.
        const data = cache.get(key) ?? fetched;
        remember(key, data);
        if (!controller.signal.aborted) setState({ key, data, error: null });
      },
      (error) => {
        if (!controller.signal.aborted) setState({ key, data: undefined, error });
      },
    );
    return () => controller.abort();
  }, [key, attempt]);

  const waiting = key !== null && state.key !== key;
  return {
    data: key === null ? undefined : state.data,
    error: waiting ? null : state.error,
    loading: waiting,
    stale: waiting && state.data !== undefined,
    retry: () => {
      setState({ key: null, data: undefined, error: null });
      setAttempt((count) => count + 1);
    },
  };
}
