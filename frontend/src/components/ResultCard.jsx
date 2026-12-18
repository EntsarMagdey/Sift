import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { Passage, Word } from "./Passage.jsx";
import { Profile, PROFILE_BINS } from "./Profile.jsx";
import { ScoreButton } from "./ScoreExplainer.jsx";
import { usePassages } from "../hooks/useSearch.js";
import { pointAt, useStageState } from "../stage/store.js";
import { formatNumber, formatScore, plural, readableUrl, safeUrl } from "../utils/formatters.js";
import { documentPath } from "../utils/query.js";

/**
 * One result. Pointing at it brings its page to the front of the stage. Moving along its waveform
 * reads the article at that place; clicking opens it there.
 */
export function ResultCard({ result, groups, reading, order, animate, onOpen }) {
  const [entered, setEntered] = useState(false);
  const [place, setPlace] = useState(null);
  const pointed = useStageState().pointed === result.doc_id;
  const passages = usePassages(result.doc_id, reading, entered);
  const passage = place === null ? undefined : nearest(passages, place);
  const lines = useMemo(
    () => result.strip.map(([group, bin, count]) => ({ group, at: bin / PROFILE_BINS, count })),
    [result.strip],
  );
  const hits = result.parts.reduce((sum, part) => sum + part.hits, 0);
  const url = safeUrl(result.url);

  function follow(event) {
    const box = event.currentTarget.getBoundingClientRect();
    setEntered(true);
    setPlace(((event.clientX - box.left) / box.width) * PROFILE_BINS);
  }

  return (
    <motion.li
      initial={animate ? { opacity: 0, y: 28 } : false}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: Math.min(order, 5) * 0.07, ease: [0.2, 0.7, 0.2, 1] }}
      onPointerEnter={(event) => event.pointerType === "mouse" && pointAt(result.doc_id)}
            onFocus={() => pointAt(result.doc_id)}
      className={`border-t py-8 transition-colors duration-300 ${pointed ? "border-ink" : "border-rule"}`}
    >
      <div className="flex items-start justify-between gap-5">
        <div className="min-w-0">
          <h2 className="title text-[1.65rem] wrap-break-word sm:text-[2rem]">
            <Link to={documentPath(result.doc_id, reading)} className="decoration-accent decoration-2 underline-offset-4 hover:underline">
              {result.title}
            </Link>
          </h2>
          <p className="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-sm text-quiet">
            {url && (
              <a href={url} target="_blank" rel="noreferrer" className="max-w-full truncate hover:text-ink hover:underline">
                {readableUrl(result.url)}
              </a>
            )}
            <span>Document {result.doc_id}</span>
            <span>{plural(result.length, "word")}</span>
          </p>
        </div>
        <ScoreButton
          docId={result.doc_id}
          title={result.title}
          reading={reading}
          aria-label={`Score ${formatScore(result.score)}, rank ${result.rank}. Show how it is calculated`}
          className="group/score shrink-0 rounded-2xl px-2 py-1 text-right transition-colors hover:bg-wash"
        >
          <span className="title block text-2xl decoration-quiet decoration-dotted decoration-2 underline-offset-6 group-hover/score:underline" data-score>
            {formatScore(result.score)}
          </span>
          <span className="text-sm text-quiet">Rank {formatNumber(result.rank)}</span>
        </ScoreButton>
      </div>

      <button
        type="button"
        tabIndex={-1}
        aria-label={`${plural(hits, "occurrence")} along the article. Open at this place`}
        className="relative mt-5 block h-12 w-full touch-pan-y"
        onPointerMove={follow}
        onPointerLeave={() => setPlace(null)}
        onClick={() => onOpen(result.doc_id, passage?.mark)}
      >
        <Profile lines={lines} groups={groups.length} className="size-full" />
        {passage && (
          <span
            aria-hidden
            className="absolute -inset-y-1 w-0.5 -translate-x-px rounded-full bg-ink"
            style={{ left: `${(passage.bin / PROFILE_BINS) * 100}%` }}
          />
        )}
      </button>

      <p className="reading mt-5 line-clamp-3 min-h-[5.25em] font-serif text-lg leading-[1.75] text-pretty">
        <Passage runs={passage?.segments ?? result.passage} />
      </p>
      <div className="mt-4 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2 text-sm">
        <ScoreParts parts={result.parts} groups={groups} className="flex flex-wrap gap-x-6 gap-y-1.5" />
        <ScoreButton docId={result.doc_id} title={result.title} reading={reading} className="link text-quiet hover:text-ink">
          How is this scored?
        </ScoreButton>
      </div>
    </motion.li>
  );
}

/** How the score adds up, one entry per query word. */
export function ScoreParts({ parts, groups, className = "" }) {
  return (
    <ul className={className}>
      {parts.map((part) => (
        <li key={part.group} className="flex items-baseline gap-2">
          <Word group={part.group} className="max-w-48 truncate">
            {groups[part.group].label.toLowerCase()}
          </Word>
          <span className="ml-auto text-quiet">
            {formatNumber(part.hits)}
            {groups[part.group].kind === "word" ? (part.hits === 1 ? " time →" : " times →") : " found →"}
          </span>
          <span className="font-semibold" data-part>
            {formatScore(part.score)}
          </span>
        </li>
      ))}
    </ul>
  );
}

function nearest(passages, place) {
  let best;
  for (const passage of passages ?? []) {
    if (!best || Math.abs(passage.bin - place) < Math.abs(best.bin - place)) best = passage;
  }
  return best;
}
