import { useSyncExternalStore } from "react";

/** Whether things may move by themselves: the visitor's system setting, and the pause button in the bar. */
const KEY = "motion";
const system = window.matchMedia("(prefers-reduced-motion: reduce)");
const listeners = new Set();
let paused = read();
show();

/** The pause button is gone, so a pause saved by an earlier version is forgotten. */
function read() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // nothing was saved
  }
  return false;
}

function show() {
  document.documentElement.toggleAttribute("data-still", paused || system.matches);
}

function notify() {
  show();
  listeners.forEach((listener) => listener());
}

system.addEventListener("change", notify);

export const isStill = () => paused || system.matches;
export const systemIsStill = () => system.matches;

/** Set by the stage when the computer is too slow for movement. */
export function setPaused(value) {
  paused = value;
  notify();
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export const useStill = () => useSyncExternalStore(subscribe, isStill);
