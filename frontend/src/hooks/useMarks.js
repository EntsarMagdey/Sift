import { useCallback, useEffect, useRef } from "react";
import { isStill } from "../utils/motion.js";

export const scrollBehavior = () => (isStill() ? "auto" : "smooth");

/** Everything above this line is covered by the bar and the profile of the article. */
const barHeight = () => document.querySelector("[data-rail]")?.getBoundingClientRect().bottom ?? 0;

/**
 * Moves between the marked words of an article. `hit` is the word to open at, counted from 1.
 * The current word is set on the DOM, so a long text never re-renders.
 */
export function useMarks(article, hit) {
  const current = useRef(null);
  const steppedAt = useRef(-Infinity);

  const show = useCallback((mark, behavior) => {
    current.current?.removeAttribute("data-current");
    mark.setAttribute("data-current", "");
    current.current = mark;
    mark.scrollIntoView({ block: "center", behavior });
  }, []);

  const step = useCallback(
    (direction, group) => {
      const selector = group === undefined ? "[data-mark]" : `[data-group="${group}"]`;
      const marks = [...(article.current?.querySelectorAll(selector) ?? [])];
      const top = barHeight();

      // Continue from the current word while it is on screen; after scrolling away, start from what is in view.
      const box = current.current?.getBoundingClientRect();
      const travelling = performance.now() - steppedAt.current < 1000; // the page may still be scrolling to it
      const inView = box && (travelling || (box.bottom > top && box.top < window.innerHeight));
      const from = inView ? Number(current.current.dataset.mark) : null;
      const ahead = (mark) => (from === null ? mark.getBoundingClientRect().top > top : Number(mark.dataset.mark) > from);
      const behind = (mark) =>
        from === null ? mark.getBoundingClientRect().bottom < window.innerHeight : Number(mark.dataset.mark) < from;

      const next = direction === 1 ? (marks.find(ahead) ?? marks[0]) : (marks.findLast(behind) ?? marks.at(-1));
      if (!next) return;
      steppedAt.current = performance.now();
      const far = Math.abs(next.getBoundingClientRect().top - window.innerHeight / 2) > window.innerHeight * 1.5;
      show(next, far ? "auto" : scrollBehavior());
    },
    [article, show],
  );

  useEffect(() => {
    const mark = hit > 0 ? article.current?.querySelector(`[data-mark="${hit - 1}"]`) : null;
    if (!mark) return undefined;
    show(mark, "auto");
    // Web fonts may still change the line breaks above the word.
    let cancelled = false;
    void document.fonts.ready.then(() => {
      if (!cancelled) mark.scrollIntoView({ block: "center" });
    });
    return () => {
      cancelled = true;
    };
  }, [article, hit, show]);

  useEffect(() => {
    function handleKey(event) {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.target instanceof HTMLElement && event.target.closest("input, textarea, select")) return;
      if (event.key === "n") step(1);
      else if (event.key === "p" || event.key === "N") step(-1);
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [step]);

  return step;
}
