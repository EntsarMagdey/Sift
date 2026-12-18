import { useEffect, useId, useRef } from "react";
import { Search, X } from "lucide-react";
import { Button } from "./Button.jsx";
import { SearchMode } from "./SearchMode.jsx";
import { useStats } from "../context/StatsContext.jsx";
import { inkStyle } from "../utils/inks.js";
import { MAX_QUERY, readQuery } from "../utils/query.js";

/**
 * A search box that shows every word in its own colour while you type.
 * `box` comes from useSearchBox. `reading` is the server's own split of a finished search; it is used
 * as long as the field still holds that search, so the colours always agree with the results.
 */
export function SearchBar({ box, reading, size = "compact", autoFocus, onArrowDown }) {
  const { text, setText, mode, setMode, problem, submit } = box;
  const { stopWords } = useStats();
  const input = useRef(null);
  const under = useRef(null);
  const problemId = useId();
  const hero = size === "hero";
  const tokens = reading?.query === text && reading.mode === mode ? reading.tokens : readQuery(text, mode, stopWords);

  function follow() {
    if (under.current && input.current) under.current.scrollLeft = input.current.scrollLeft;
  }
  useEffect(follow);

  useEffect(() => {
    function focusOnSlash(event) {
      const typing = event.target instanceof HTMLElement && event.target.closest("input, textarea, select");
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || typing) return;
      event.preventDefault();
      input.current?.focus();
      input.current?.select();
    }
    document.addEventListener("keydown", focusOnSlash);
    return () => document.removeEventListener("keydown", focusOnSlash);
  }, []);

  function handleSubmit(event) {
    event.preventDefault();
    if (!submit()) input.current?.focus();
  }

  const field = (
    <div className="flex min-w-0 flex-1 items-center">
      <div className="relative min-w-0 flex-1">
        {/* This copy lies exactly under the input and is what you see. The input's own letters are transparent. */}
        <div
          ref={under}
          aria-hidden
          className="pointer-events-none absolute inset-0 flex items-center overflow-hidden whitespace-pre"
        >
          <span className="px-[0.08em] leading-none">
            {split(text, tokens).map(({ part, token }) =>
              token?.status === "term" ? (
                <span
                  key={token.start}
                  className="text-(--hl-text)"
                  style={inkStyle(token.group)}
                >
                  {part}
                </span>
              ) : (
                part
              ),
            )}
          </span>
        </div>
        <input
          ref={input}
          type="text"
          enterKeyHint="search"
          autoComplete="off"
          autoCorrect="off"
          autoCapitalize="off"
          spellCheck={false}
          value={text}
          onScroll={follow}
          onSelect={follow}
          className="relative block w-full bg-transparent px-[0.08em] py-[0.3em] leading-none text-transparent caret-accent placeholder:text-quiet focus-visible:outline-none"
          aria-label="Search the collection"
          aria-keyshortcuts="/"
          aria-invalid={Boolean(problem)}
          aria-describedby={problem ? problemId : undefined}
          maxLength={MAX_QUERY}
          autoFocus={autoFocus}
          placeholder={hero ? (mode === "wildcard" ? "Type a pattern, such as comput*" : "Search for anything") : "Search"}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key !== "ArrowDown" || !onArrowDown) return;
            event.preventDefault();
            onArrowDown();
          }}
        />
      </div>
      {text && (
        <button
          type="button"
          aria-label="Clear the search"
          onClick={() => {
            setText("");
            input.current?.focus();
          }}
          className="ml-2 grid size-9 shrink-0 place-items-center rounded-full text-quiet hover:text-ink"
        >
          <X className={hero ? "size-6" : "size-5"} aria-hidden />
        </button>
      )}
    </div>
  );

  const message = problem && (
    <p id={problemId} role="alert" className="text-[15px] font-semibold">
      {problem}
    </p>
  );

  if (hero) {
    return (
      <form role="search" onSubmit={handleSubmit}>
        <div className="flex flex-wrap items-center gap-x-2 gap-y-2 sm:flex-nowrap sm:gap-x-4">
          <div className="w-full min-w-0 flex-1 px-2 text-[clamp(1.4rem,2.2vw,1.75rem)] font-medium tracking-[-0.02em] max-sm:flex-none">{field}</div>
          <SearchMode mode={mode} onChange={setMode} />
          <Button type="submit" size="large" className="max-sm:ml-auto max-sm:h-11 max-sm:px-4">
            <Search aria-hidden /> Search
          </Button>
        </div>
        {message}
      </form>
    );
  }

  return (
    <form role="search" onSubmit={handleSubmit} className="relative flex min-w-0 flex-1 items-center gap-2.5">
      <div className="flex min-w-0 flex-1 rounded-full bg-wash/70 px-4 py-0.5 text-lg font-medium tracking-[-0.02em]">{field}</div>
      <SearchMode mode={mode} onChange={setMode} className="max-sm:hidden" />
      <Button type="submit" aria-label="Search" className="px-3.5!">
        <Search aria-hidden />
      </Button>
      {message && <div className="absolute top-full right-0 left-0 z-10 mt-4 rounded-2xl bg-accent px-4 py-3 text-on-accent">{message}</div>}
    </form>
  );
}

function split(text, tokens) {
  const parts = [];
  let cursor = 0;
  for (const token of tokens) {
    if (token.start < cursor) continue;
    if (token.start > cursor) parts.push({ part: text.slice(cursor, token.start) });
    parts.push({ part: text.slice(token.start, token.end), token });
    cursor = token.end;
  }
  parts.push({ part: text.slice(cursor) });
  return parts;
}
