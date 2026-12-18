import { useEffect, useRef, useState } from "react";
import { Profile } from "./Profile.jsx";

/** The profile of the open article, kept in view while reading: it shows where you are and takes you elsewhere. */
export function Rail({ article, groups }) {
  const [lines, setLines] = useState([]);
  const view = useRef(null);

  // Measure where every marked word ended up, and again whenever the text reflows.
  useEffect(() => {
    const element = article.current;
    function measure() {
      const box = element.getBoundingClientRect();
      setLines(
        [...element.querySelectorAll("[data-mark]")].map((mark) => ({
          group: Number(mark.dataset.group),
          at: (mark.getBoundingClientRect().top - box.top) / box.height,
          count: 1,
        })),
      );
    }
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [article]);

  useEffect(() => {
    function follow() {
      if (!article.current) return;
      const box = article.current.getBoundingClientRect();
      const share = (pixels) => Math.min(1, Math.max(0, pixels / box.height));
      const start = share(-box.top);
      view.current.style.left = `${start * 100}%`;
      view.current.style.width = `${(share(window.innerHeight - box.top) - start) * 100}%`;
    }
    follow();
    window.addEventListener("scroll", follow, { passive: true });
    window.addEventListener("resize", follow);
    return () => {
      window.removeEventListener("scroll", follow);
      window.removeEventListener("resize", follow);
    };
  }, [article, lines]);

  function scrollToPointer(event) {
    const bar = event.currentTarget.getBoundingClientRect();
    const box = article.current.getBoundingClientRect();
    const at = Math.min(1, Math.max(0, (event.clientX - bar.left) / bar.width));
    window.scrollTo({ top: window.scrollY + box.top + at * box.height - window.innerHeight / 2 });
  }

  return (
    <div className="no-print sticky top-0 z-20 -mt-[calc(var(--bar)-1.5rem)] px-5 pt-(--bar) sm:px-10">
      <div aria-hidden className="absolute inset-0 bg-paper" />
      <div
        aria-hidden
        data-rail
        className="relative h-16 cursor-pointer touch-none border-b border-rule"
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          scrollToPointer(event);
        }}
        onPointerMove={(event) => {
          if (event.currentTarget.hasPointerCapture(event.pointerId)) scrollToPointer(event);
        }}
      >
        <Profile lines={lines} groups={groups} className="size-full" />
        <div ref={view} className="pointer-events-none absolute inset-y-0 min-w-1.5 rounded-lg border-2 border-ink bg-ink/8" />
      </div>
    </div>
  );
}
