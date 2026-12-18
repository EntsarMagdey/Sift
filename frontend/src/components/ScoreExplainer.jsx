import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { X } from "lucide-react";
import { ErrorMessage } from "./ErrorMessage.jsx";
import { Word } from "./Passage.jsx";
import { useResource } from "../hooks/useResource.js";
import { getScore } from "../services/searchService.js";
import { formatNumber, formatScore, plural } from "../utils/formatters.js";
import { inkStyle } from "../utils/inks.js";

const fixed = (value, digits = 2) => value.toFixed(digits);

/** Opens the calculation of one score. `children` is what the reader clicks. */
export function ScoreButton({ docId, title, reading, className = "", children, ...props }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className={className} {...props}>
        {children}
      </button>
      {open && <ScoreDialog docId={docId} title={title} reading={reading} onClose={() => setOpen(false)} />}
    </>
  );
}

function ScoreDialog({ docId, title, reading, onClose }) {
  const dialog = useRef(null);
  const closing = useRef(onClose);
  useEffect(() => {
    closing.current = onClose;
  });
  useEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.open && element.close();
  }, []);
  // Plays the closing animation first; the "close" event then unmounts the dialog.
  const shut = () => {
    const element = dialog.current;
    if (!element?.open || element.hasAttribute("data-closing")) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.hasAttribute("data-still")) {
      element.close();
      return;
    }
    element.setAttribute("data-closing", "");
    setTimeout(() => element.close(), 190);
  };
  const { data, error, retry } = useResource(`score/${reading.mode}/${reading.query}/${docId}`, (signal) =>
    getScore(docId, reading, signal),
  );

  return (
    <dialog
      ref={dialog}
      aria-labelledby="score-title"
      onClose={() => closing.current()}
      onCancel={(event) => {
        event.preventDefault();
        shut();
      }}
      onClick={(event) => event.target === dialog.current && shut()}
      className="pointer-events-auto m-auto max-h-[92dvh] w-[min(60rem,calc(100vw-1.5rem))] overflow-y-auto overscroll-contain rounded-[2rem] border border-rule bg-paper p-0 text-ink backdrop:bg-black/55 backdrop:backdrop-blur-md"
    >
      <div className="p-6 sm:p-10">
        <header className="flex items-start justify-between gap-6">
          <div className="min-w-0">
            <p className="text-[13px] font-semibold tracking-[0.16em] text-quiet uppercase">Inside the score</p>
            <h2 id="score-title" className="display mt-2 text-[clamp(2rem,5vw,3.25rem)] wrap-break-word">
              {title}
            </h2>
          </div>
          <button
            type="button"
            onClick={shut}
            aria-label="Close"
            className="grid size-11 shrink-0 place-items-center rounded-full bg-wash transition-colors hover:bg-rule"
          >
            <X className="size-5" aria-hidden />
          </button>
        </header>
        {data ? (
          <Breakdown data={data} />
        ) : error ? (
          <div className="mt-8">
            <ErrorMessage error={error} onRetry={retry} />
          </div>
        ) : (
          <p role="status" className="mt-10 text-lg text-quiet">
            Working it out
          </p>
        )}
      </div>
    </dialog>
  );
}

function Breakdown({ data }) {
  const parts = data.groups;
  return (
    <div className="mt-8 flex flex-col gap-5">
      <p className="max-w-[62ch] text-[17px] leading-relaxed text-pretty text-quiet">
        For every word of the search, two things are measured and multiplied: how rare the word is across all articles, and how
        often it occurs in this one. The products add up to the score.
      </p>

      <Card order={0} step={1} title="How long the article is">
        <p className="text-pretty">
          This article has <strong>{formatNumber(data.words)}</strong> words. Without the common words the index leaves out,{" "}
          <strong>{formatNumber(data.length)}</strong> remain, and these are what count; the average article keeps{" "}
          <strong>{formatNumber(Math.round(data.average_length))}</strong>. A long article uses every word more often, so its counts
          are scaled by
        </p>
        <Equation>
          <V>norm</V> = 1 − <N>{data.b}</N> + <N>{data.b}</N> × <N>{formatNumber(data.length)}</N> /{" "}
          <N>{formatNumber(Math.round(data.average_length))}</N> = <R>{fixed(data.norm)}</R>
        </Equation>
        <p className="text-sm text-quiet">
          {data.norm > 1.02
            ? "It is longer than average, so each occurrence counts for a little less."
            : data.norm < 0.98
              ? "It is shorter than average, so each occurrence counts for a little more."
              : "It is about as long as the average article, so its counts stay as they are."}{" "}
          b = {data.b} decides how much length matters.
        </p>
      </Card>

      {parts.map((group, index) =>
        group.kind === "word" ? (
          <WordCard key={group.group} order={index + 1} step={index + 2} group={group} data={data} />
        ) : (
          <PatternCard key={group.group} order={index + 1} step={index + 2} group={group} />
        ),
      )}

      <Card order={parts.length + 1} step={parts.length + 2} title="The score">
        <Equation big>
          {parts.map((group, index) => (
            <span key={group.group}>
              {index > 0 && " + "}
              <span style={inkStyle(group.group)} className="font-semibold text-(--hl-text)">
                {formatScore(group.score)}
              </span>
            </span>
          ))}
          {parts.length > 1 && " = "}
          {parts.length > 1 && <R>{formatScore(data.score)}</R>}
        </Equation>
        <p className="text-sm text-quiet">
          The ranking compares only these sums: the article with the highest one comes first.
        </p>
      </Card>
    </div>
  );
}

function WordCard({ order, step, group, data }) {
  const [term] = group.terms;
  const ceiling = data.k1 + 1;
  return (
    <Card
      order={order}
      step={step}
      title={
        <>
          <Word group={group.group}>{group.label.toLowerCase()}</Word>
          {term.word !== group.label.toLowerCase() && (
            <span className="text-base font-normal text-quiet">
              stored as <code className="font-semibold text-ink">{term.stem}</code>
            </span>
          )}
        </>
      }
      aside={<span className="title text-2xl">+{formatScore(group.score)}</span>}
    >
      <div className="grid gap-x-10 gap-y-6 lg:grid-cols-2">
        <div className="flex flex-col gap-2">
          <h4 className="font-semibold">How rare it is</h4>
          <p className="text-quiet">
            Found in {plural(term.df, "article")} of {formatNumber(data.total_documents)}. The rarer a word, the more it tells
            articles apart.
          </p>
          <Equation>
            <V>idf</V> = ln( (<N>{formatNumber(data.total_documents)}</N> + 1) / (<N>{formatNumber(term.df)}</N> + 1) ) + 1 ={" "}
            <R>{fixed(term.idf)}</R>
          </Equation>
          <Rarity df={term.df} total={data.total_documents} group={group.group} />
        </div>
        <div className="flex flex-col gap-2">
          <h4 className="font-semibold">How often it occurs here</h4>
          <p className="text-quiet">
            {plural(term.tf, "time")} in this article. Each repetition adds less than the one before, and the total never passes{" "}
            {fixed(ceiling, 1)}.
          </p>
          <Equation>
            <V>tf</V> = <N>{formatNumber(term.tf)}</N> × {fixed(ceiling, 1)} / ( <N>{formatNumber(term.tf)}</N> + {data.k1} ×{" "}
            <N>{fixed(data.norm)}</N> ) = <R>{fixed(term.saturated)}</R>
          </Equation>
          <Saturation tf={term.tf} norm={data.norm} k1={data.k1} group={group.group} />
        </div>
      </div>
      <div className="border-t border-rule pt-4">
        <Equation>
          <R>{fixed(term.saturated)}</R> × <R>{fixed(term.idf)}</R>
          {term.repeats > 1 && (
            <>
              {" "}
              × <N>{term.repeats}</N> <span className="text-sm text-quiet">(typed {term.repeats} times)</span>
            </>
          )}{" "}
          ={" "}
          <span style={inkStyle(group.group)} className="font-semibold text-(--hl-text)">
            {formatScore(term.weight)}
          </span>
        </Equation>
      </div>
    </Card>
  );
}

function PatternCard({ order, step, group }) {
  return (
    <Card
      order={order}
      step={step}
      title={<Word group={group.group}>{group.label.toLowerCase()}</Word>}
      aside={<span className="title text-2xl">+{formatScore(group.score)}</span>}
    >
      <p className="text-quiet">
        A pattern counts every indexed word that fits it, each with its own rarity and count. Here {plural(group.terms.length + group.hidden_terms, "word")}{" "}
        of the article fit.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[34rem] text-left text-[15px] tabular-nums">
          <thead className="text-sm text-quiet">
            <tr className="border-b border-rule">
              <th className="py-2 pr-4 font-medium">Word</th>
              <th className="py-2 pr-4 text-right font-medium">Times here</th>
              <th className="py-2 pr-4 text-right font-medium">Articles</th>
              <th className="py-2 pr-4 text-right font-medium">idf</th>
              <th className="py-2 pr-4 text-right font-medium">tf</th>
              <th className="py-2 text-right font-medium">Adds</th>
            </tr>
          </thead>
          <tbody>
            {group.terms.map((term) => (
              <tr key={term.stem} className="border-b border-rule last:border-0">
                <td className="py-2 pr-4 font-semibold">{term.word}</td>
                <td className="py-2 pr-4 text-right">{formatNumber(term.tf)}</td>
                <td className="py-2 pr-4 text-right">{formatNumber(term.df)}</td>
                <td className="py-2 pr-4 text-right">{fixed(term.idf)}</td>
                <td className="py-2 pr-4 text-right">{fixed(term.saturated)}</td>
                <td className="py-2 text-right font-semibold">{formatScore(term.weight)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {group.hidden_terms > 0 && (
        <p className="text-sm text-quiet">
          and {plural(group.hidden_terms, "more word")}, adding {formatScore(group.hidden_score)} together.
        </p>
      )}
    </Card>
  );
}

function Card({ order, step, title, aside, children }) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, delay: order * 0.08, ease: [0.2, 0.7, 0.2, 1] }}
      className="flex flex-col gap-4 rounded-3xl bg-sheet p-5 text-[16px] leading-relaxed sm:p-7"
    >
      <header className="flex items-center justify-between gap-4">
        <h3 className="title flex flex-wrap items-center gap-3 text-xl">
          <span className="grid size-7 place-items-center rounded-full bg-ink text-sm text-paper tabular-nums">{step}</span>
          {title}
        </h3>
        {aside}
      </header>
      {children}
    </motion.section>
  );
}

const Equation = ({ big = false, children }) => (
  <p className={`scroll-soft overflow-x-auto rounded-2xl bg-wash px-4 py-3 whitespace-nowrap tabular-nums ${big ? "title text-2xl" : "text-[15px]"}`}>
    {children}
  </p>
);
const V = ({ children }) => <em className="font-semibold text-quiet">{children}</em>;
const N = ({ children }) => <span className="font-semibold">{children}</span>;
const R = ({ children }) => <strong className="font-bold">{children}</strong>;

/** Where the word stands between "in one article" and "in every article". */
function Rarity({ df, total, group }) {
  const share = Math.max(0.004, df / total);
  return (
    <div className="mt-1">
      <div className="relative h-2 overflow-hidden rounded-full bg-wash">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${share * 100}%` }}
          transition={{ duration: 0.9, delay: 0.3, ease: [0.2, 0.7, 0.2, 1] }}
          style={inkStyle(group)}
          className="absolute inset-y-0 left-0 rounded-full bg-(--hl)"
        />
      </div>
      <p className="mt-1.5 flex justify-between text-xs text-quiet">
        <span>{((df / total) * 100).toFixed(df / total < 0.1 ? 1 : 0)}% of articles</span>
        <span>every article</span>
      </p>
    </div>
  );
}

/** The curve of tf: steep for the first occurrences, then flat towards its ceiling. */
function Saturation({ tf, norm, k1, group }) {
  const width = 320;
  const height = 120;
  const pad = { left: 8, right: 8, top: 18, bottom: 22 };
  const ceiling = k1 + 1;
  const most = Math.max(20, tf * 2.5);
  const x = (count) => pad.left + (Math.log1p(count) / Math.log1p(most)) * (width - pad.left - pad.right);
  const y = (value) => height - pad.bottom - (value / ceiling) * (height - pad.top - pad.bottom);
  const curve = (n) =>
    Array.from({ length: 80 }, (_, index) => {
      const count = Math.expm1((index / 79) * Math.log1p(most));
      const value = (count * ceiling) / (count + k1 * n);
      return `${index ? "L" : "M"}${x(count).toFixed(1)},${y(value).toFixed(1)}`;
    }).join("");
  const value = (tf * ceiling) / (tf + k1 * norm);

  return (
    <figure className="mt-1" style={inkStyle(group)}>
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full max-w-md overflow-visible" role="img" aria-label={`tf grows from 0 towards ${ceiling}; at ${tf} it is ${value.toFixed(2)}`}>
        <line x1={pad.left} x2={width - pad.right} y1={y(ceiling)} y2={y(ceiling)} className="stroke-quiet" strokeDasharray="3 4" strokeWidth="1" />
        <text x={width - pad.right} y={y(ceiling) - 6} textAnchor="end" className="fill-quiet text-[10px]">
          ceiling {ceiling.toFixed(1)}
        </text>
        <line x1={pad.left} x2={width - pad.right} y1={y(0)} y2={y(0)} className="stroke-rule" strokeWidth="1" />
        {Math.abs(norm - 1) > 0.05 && <path d={curve(1)} fill="none" className="stroke-rule" strokeWidth="1.5" />}
        <motion.path
          d={curve(norm)}
          fill="none"
          stroke="var(--hl-text)"
          strokeWidth="2.5"
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 1, delay: 0.3, ease: [0.3, 0.6, 0.2, 1] }}
        />
        <motion.circle
          cx={x(tf)}
          cy={y(value)}
          r="5"
          fill="var(--hl)"
          stroke="var(--hl-text)"
          strokeWidth="2"
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 1.1, type: "spring", bounce: 0.5 }}
        />
        <text x={pad.left} y={height - 6} className="fill-quiet text-[10px]">
          0 times
        </text>
        <text x={width - pad.right} y={height - 6} textAnchor="end" className="fill-quiet text-[10px]">
          {formatNumber(Math.round(most))} times
        </text>
      </svg>
      {Math.abs(norm - 1) > 0.05 && (
        <figcaption className="mt-1 text-xs text-quiet">The grey curve is an article of average length.</figcaption>
      )}
    </figure>
  );
}
