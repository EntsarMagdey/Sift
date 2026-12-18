import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { Credit } from "../components/Footer.jsx";
import { SearchBar } from "../components/SearchBar.jsx";
import { Suggestions } from "../components/Suggestions.jsx";
import { WildcardGuide } from "../components/WildcardGuide.jsx";
import { useStats } from "../context/StatsContext.jsx";
import { useHistory } from "../hooks/useHistory.js";
import { useSearchBox } from "../hooks/useSearch.js";
import { useStage } from "../stage/store.js";
import { formatDuration, formatNumber } from "../utils/formatters.js";
import { useStill } from "../utils/motion.js";
import { lastPiece, searchPath, worthPreviewing } from "../utils/query.js";

/** The archive, with the best pages stepping forward while you type. */
export function Home() {
  const { stats, refresh } = useStats();
  const box = useSearchBox();
  const { text, mode } = box;
  const firstWord = useRef(null);

  // The query figures change with every search, so ask again on each visit.
  useEffect(refresh, [refresh]);

  const settled = useSettled(worthPreviewing(text, mode) ? text.trim() : "", 300);
  // Until something is typed, the archive answers one example after the other.
  const shown = useTour(stats.examples, !text);
  useStage({ view: text ? "home" : "cover", query: text ? settled : shown, mode: text ? mode : "normal" });
  const piece = lastPiece(text, mode);

  function pick(word) {
    const query = text.slice(0, text.length - piece.length) + word;
    box.submit(query, /[*?]/.test(query) ? "wildcard" : "normal");
  }

  return (
    <main>
      <title>Recto</title>
      <div className="flex h-[calc(100dvh-var(--bar))] min-h-[34rem] flex-col items-center px-4 pb-4 text-center sm:px-8">
        {/* The headline leaves while something is typed, and the search box takes its place. */}
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={text ? { opacity: 0, height: 0, y: -40 } : { opacity: 1, height: "auto", y: 0 }}
          transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}
          className="over-stage"
        >
          <h1 className="display pt-[5vh] text-[clamp(2.6rem,min(6vw,10.5vh),5.5rem)]">
            {formatNumber(stats.total_documents)} articles.
            <br />
            The right one steps forward.
          </h1>
          <p className="mx-auto mt-5 mb-8 max-w-[44ch] text-lg text-pretty sm:text-xl">
            A search engine over English Wikipedia. Start typing, and the best pages come out of the archive.
          </p>
        </motion.div>

        <div className="pointer-events-auto w-full max-w-4xl">
          <div className="glass rounded-[2rem] p-3 text-left sm:rounded-full sm:pl-5">
            <SearchBar box={box} size="hero" autoFocus onArrowDown={() => firstWord.current?.focus()} />
          </div>
          <div data-above-stage className="over-stage mt-4 flex min-h-9 justify-center">
            {piece ? (
              <Suggestions piece={piece} onPick={pick} firstWord={firstWord} />
            ) : mode === "wildcard" ? (
              <WildcardGuide className="flex flex-wrap justify-center gap-x-6 gap-y-1 text-[15px]" />
            ) : (
              <Ideas examples={stats.examples} shown={shown} />
            )}
          </div>
        </div>

        {/* One quiet line instead of a box: the sheets above it stay whole. */}
        <motion.div
          data-below-stage
          animate={{ opacity: text ? 0 : 1 }}
          className="over-stage pointer-events-auto mt-auto flex w-full flex-wrap items-baseline justify-between gap-x-8 gap-y-1 pt-3 text-left text-sm"
        >
          <dl aria-label="System figures" className="flex flex-wrap gap-x-6 gap-y-1 text-quiet">
            <Figure value={formatNumber(stats.total_documents)} label="documents" />
            <Figure value={formatNumber(stats.indexed_terms)} label="indexed terms" />
            <Figure value={formatNumber(stats.total_queries)} label="searches" />
            <Figure value={formatDuration(stats.average_search_time)} label="on average" />
          </dl>
          <Credit />
        </motion.div>
      </div>
    </main>
  );
}

function Figure({ value, label }) {
  return (
    <div className="flex items-baseline gap-1.5">
      <dd className="font-semibold text-ink tabular-nums">{value}</dd>
      <dt>{label}</dt>
    </div>
  );
}

/** Something to start with: examples, then the visitor's own latest searches. */
function Ideas({ examples, shown }) {
  const recent = useHistory()
    .filter((item) => !examples.includes(item.query.toLowerCase()))
    .slice(0, 3);
  return (
    <p className="flex flex-wrap justify-center gap-x-5 gap-y-1 text-[15px]">
      <span>Try</span>
      {examples.map((example) => (
        <Link
          key={example}
          to={searchPath({ query: example })}
          className={example === shown ? "link decoration-current!" : "link"}
        >
          {example}
        </Link>
      ))}
      {recent.length > 0 && <span className="max-sm:hidden">or again</span>}
      {recent.map((item) => (
        <Link key={`${item.mode}/${item.query}`} to={searchPath(item)} className="link max-w-48 truncate max-sm:hidden">
          {item.query}
        </Link>
      ))}
    </p>
  );
}

/** Walks through the examples, a few seconds each. When motion is off, it stays at one. */
function useTour(examples, running) {
  const still = useStill();
  const [step, setStep] = useState(-1);
  useEffect(() => {
    if (!running || !examples.length || still) return undefined;
    const first = setTimeout(() => setStep((current) => current + 1), 900);
    const rest = setInterval(() => setStep((current) => current + 1), 7000);
    return () => {
      clearTimeout(first);
      clearInterval(rest);
    };
  }, [examples.length, running, still]);
  if (!running || !examples.length || (step < 0 && !still)) return "";
  return examples[Math.max(0, step) % examples.length];
}

/** The value once it has stopped changing for a moment. */
function useSettled(value, delay) {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return settled;
}
