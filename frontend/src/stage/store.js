import { useEffect, useSyncExternalStore } from "react";

/**
 * What the pages ask the stage to show. The stage stays alive while the pages change in front of it.
 * `pages` are the sheets that step forward, as { doc_id, title, passage }, where
 * the passage is the text printed on it. Left out, the stage asks
 * the server for the best matches of `query` itself.
 */
let state = { view: "home", query: "", mode: "normal", pages: undefined, pointed: null };
const listeners = new Set();

function update(change) {
  if (Object.entries(change).every(([key, value]) => state[key] === value)) return;
  state = { ...state, ...change };
  listeners.forEach((listener) => listener());
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export const useStageState = () => useSyncExternalStore(subscribe, () => state);

/** Called by a page. `pages` must keep its identity between renders. */
export function useStage({ view, query = "", mode = "normal", pages }) {
  useEffect(() => update({ view, query, mode, pages }), [view, query, mode, pages]);
  useEffect(() => update({ pointed: null }), [view, query, mode]);
}

/** Brings one sheet to the front, or the first one again. */
export const pointAt = (docId) => update({ pointed: docId });
