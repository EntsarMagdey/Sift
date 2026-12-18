import { useSyncExternalStore } from "react";

const KEY = "search-history";
const LIMIT = 12;
const listeners = new Set();

let searches = read();

function read() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    return Array.isArray(saved) ? saved.filter((item) => typeof item?.query === "string" && item.query).slice(0, LIMIT) : [];
  } catch {
    return []; // storage is blocked or damaged; history is only a convenience
  }
}

function change(next) {
  searches = next;
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // Still kept for this visit.
  }
  listeners.forEach((listener) => listener());
}

const same = (a, b) => a.query.toLowerCase() === b.query.toLowerCase() && a.mode === b.mode;

export function rememberSearch(search) {
  change([search, ...searches.filter((item) => !same(item, search))].slice(0, LIMIT));
}

export const forgetSearch = (search) => change(searches.filter((item) => !same(item, search)));
export const clearHistory = () => change([]);

function subscribe(listener) {
  function otherTab(event) {
    if (event.key !== KEY) return;
    searches = read();
    listener();
  }
  listeners.add(listener);
  window.addEventListener("storage", otherTab);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", otherTab);
  };
}

/** The latest searches of this browser, newest first. */
export const useHistory = () => useSyncExternalStore(subscribe, () => searches);
