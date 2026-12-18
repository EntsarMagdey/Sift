import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, Search, X } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button.jsx";
import { ErrorMessage } from "../components/ErrorMessage.jsx";
import { Footer } from "../components/Footer.jsx";
import { useStats } from "../context/StatsContext.jsx";
import { useResource } from "../hooks/useResource.js";
import { getTerm } from "../services/searchService.js";
import { useStage } from "../stage/store.js";
import { formatNumber, plural } from "../utils/formatters.js";
import { inkStyle } from "../utils/inks.js";
import { documentPath, searchPath } from "../utils/query.js";

const EASE = [0.2, 0.7, 0.2, 1];

/** /index?w=word: what the inverted index stores for one word. */
export function IndexExplorer() {
  const [params, setParams] = useSearchParams();
  const word = (params.get("w") ?? "").trim().slice(0, 60);
  const [text, setText] = useState(word);
  const { data, error, retry, stale } = useResource(word ? `term/${word.toLowerCase()}` : null, (signal) => getTerm(word, signal));
  // The sheets of the articles that hold the word turn towards the visitor.
  useStage({ view: "archive", query: data?.state === "found" ? word : "" });

  // Typing waits for a pause; the address keeps the word, so the page can be shared and reloaded.
  useEffect(() => {
    const timer = setTimeout(() => {
      const wanted = text.trim();
      if (wanted !== word) setParams(wanted ? { w: wanted } : {}, { replace: true });
    }, 280);
    return () => clearTimeout(timer);
  }, [text, word, setParams]);

  // Going back or following a link changes the word from outside.
  const [shown, setShown] = useState(word);
  if (shown !== word) {
    setShown(word);
    if (text.trim() !== word) setText(word);
  }

  return (
    <>
      <main>
        <title>{word ? `${word} in the index – Recto` : "Index – Recto"}</title>
        <section className="flex min-h-[calc(52svh-var(--bar))] flex-col items-center justify-end px-4 pb-10 text-center sm:px-8">
          <p className="over-stage text-[13px] font-semibold tracking-[0.16em] text-quiet uppercase">Inside the index</p>
          <h1 className="display over-stage mt-3 max-w-[14em] text-[clamp(2.4rem,6vw,5.2rem)]">Every place a word lives</h1>
          <form
            role="search"
            onSubmit={(event) => {
              event.preventDefault();
              setParams(text.trim() ? { w: text.trim() } : {}, { replace: true });
            }}
            className="glass pointer-events-auto mt-9 flex w-full max-w-2xl items-center gap-3 rounded-full py-2 pr-2 pl-6"
          >
            <Search className="size-5 shrink-0 text-quiet" aria-hidden />
            <input
              type="search"
              value={text}
              autoFocus
              maxLength={60}
              spellCheck={false}
              aria-label="Word to look up"
              placeholder="Look up a word"
              onChange={(event) => setText(event.target.value)}
              className="title min-w-0 flex-1 bg-transparent py-2 text-2xl outline-none placeholder:text-quiet/70"
            />
            {text && (
              <button
                type="button"
                aria-label="Clear"
                onClick={() => setText("")}
                className="grid size-10 shrink-0 place-items-center rounded-full text-quiet transition-colors hover:bg-wash hover:text-ink"
              >
                <X className="size-5" aria-hidden />
              </button>
            )}
          </form>
          <Ideas word={word} onPick={setText} />
        </section>

        <div className="pointer-events-auto min-h-[48svh] rounded-t-[2rem] border-t border-rule bg-paper">
          <div className={`mx-auto max-w-6xl px-5 pt-12 pb-28 transition-opacity sm:px-10 ${stale ? "opacity-50" : ""}`}>
            {!word ? (
              <Explained />
            ) : error ? (
              <ErrorMessage error={error} onRetry={retry} />
            ) : !data ? (
              <p role="status" className="text-lg text-quiet">
                Reading the index
              </p>
            ) : data.state === "found" ? (
              <Found key={data.stem} data={data} />
            ) : (
              <NotFound data={data} onPick={setText} />
            )}
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}

/** Words chosen to show different kinds of entries: rare and common, short and long lists. */
const IDEAS = ["pyramids", "telescope", "jazz", "photosynthesis", "democracy", "volcano", "quantum", "dinosaurs"];

/** A share as a percentage that never rounds up to 100% or down to 0%. */
function percent(share) {
  const value = share * 100;
  if (value >= 99.5) return `${Math.min(99.9, Math.floor(value * 10) / 10)}%`;
  if (value < 0.5) return `${Math.max(0.1, Math.ceil(value * 10) / 10)}%`;
  return `${Math.round(value)}%`;
}

function Ideas({ word, onPick }) {
  return (
    <p className="over-stage pointer-events-auto mt-5 flex min-h-8 flex-wrap items-center justify-center gap-x-4 gap-y-1 text-[15px]">
      <span className="text-quiet">Try</span>
      {IDEAS.map((idea) => (
        <button key={idea} type="button" onClick={() => onPick(idea)} className={`link ${idea === word.toLowerCase() ? "decoration-current!" : ""}`}>
          {idea}
        </button>
      ))}
    </p>
  );
}

function Explained() {
  return (
    <div className="grid gap-10 text-lg leading-relaxed md:grid-cols-3">
      {[
        ["A list per word", "Before any search, every article was read once. For each word, the index wrote down which articles use it."],
        ["Counts and places", "With every article it noted how often the word occurs there and at which positions, so matches can be shown."],
        ["Found at once", "A search never reads the articles again. It looks up its words in this list, which takes a few milliseconds."],
      ].map(([title, text], index) => (
        <motion.section
          key={title}
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: index * 0.08, ease: EASE }}
        >
          <h2 className="title mb-2 text-2xl">{title}</h2>
          <p className="text-pretty text-quiet">{text}</p>
        </motion.section>
      ))}
    </div>
  );
}

function NotFound({ data, onPick }) {
  const { stats } = useStats();
  if (data.state === "empty") return <p className="text-lg">The index only holds the letters a to z and digits.</p>;
  if (data.state === "stopword") {
    return (
      <div className="max-w-[60ch] text-lg leading-relaxed">
        <h2 className="display mb-5 text-4xl">“{data.word}” is a stop word</h2>
        <p className="text-pretty">
          Words this common appear in nearly every article, so they can't tell articles apart. They are dropped before indexing, and the
          index has no list for them. These are some of the {formatNumber(stats.stop_words.length)} stop words:
        </p>
        <p className="mt-5 text-quiet">{stats.stop_words.slice(0, 40).join(", ")} …</p>
      </div>
    );
  }
  return (
    <div className="max-w-[60ch] text-lg leading-relaxed">
      <h2 className="display mb-5 text-4xl">No article uses “{data.word}”</h2>
      <p>
        Its stem, <code className="font-semibold">{data.stem}</code>, has no list in the index.
        {data.suggestions.length > 0 && (
          <>
            {" "}
            Did you mean{" "}
            {data.suggestions.map((word, index) => (
              <span key={word}>
                {index > 0 && (index === data.suggestions.length - 1 ? " or " : ", ")}
                <button type="button" onClick={() => onPick(word)} className="link font-semibold">
                  {word}
                </button>
              </span>
            ))}
            ?
          </>
        )}
      </p>
    </div>
  );
}

function Found({ data }) {
  const widest = Math.max(...data.spread.map((bucket) => bucket.documents));
  const share = data.documents / data.total_documents;
  return (
    <div className="flex flex-col gap-16">
      <Journey data={data} />

      <dl className="grid grid-cols-2 gap-x-8 gap-y-10 lg:grid-cols-4">
        <Figure order={0} value={formatNumber(data.documents)} label={`articles of ${formatNumber(data.total_documents)}`} />
        <Figure order={1} value={formatNumber(data.occurrences)} label="occurrences in all" />
        <Figure order={2} value={data.idf.toFixed(2)} label="idf, its weight for rarity" />
        <Figure
          order={3}
          value={`${(share < 0.01 ? share * 100 : Math.round(share * 100)).toLocaleString("en-US", { maximumFractionDigits: 1 })}%`}
          label={
            data.commoner_than > 0
              ? `of articles; more widespread than ${percent(data.commoner_than)} of indexed words`
              : "of articles; no indexed word is rarer"
          }
        />
      </dl>

      <section aria-labelledby="spread" className="grid gap-x-16 gap-y-8 lg:grid-cols-[1fr_1.2fr]">
        <div>
          <h2 id="spread" className="title mb-2 text-2xl">
            How often it occurs in an article
          </h2>
          <p className="text-pretty text-quiet">
            Most words are mentioned once or twice in passing. An article about the subject repeats it, and that is what tf counts.
          </p>
        </div>
        <ul className="flex flex-col gap-2.5">
          {data.spread.map((bucket, index) => (
            <li key={bucket.label} className="grid grid-cols-[5.5rem_1fr_3.5rem] items-center gap-4 text-[15px] tabular-nums">
              <span className="text-quiet">{bucket.label === "1" ? "once" : `${bucket.label} times`}</span>
              <span className="h-3 overflow-hidden rounded-full bg-wash">
                <motion.span
                  className="block h-full rounded-full bg-(--hl)"
                  style={inkStyle(0)}
                  initial={{ width: 0 }}
                  animate={{ width: `${(bucket.documents / widest) * 100}%` }}
                  transition={{ duration: 0.8, delay: 0.2 + index * 0.06, ease: EASE }}
                />
              </span>
              <span className="text-right font-semibold">{formatNumber(bucket.documents)}</span>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="postings">
        <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 id="postings" className="title text-2xl">
              The posting list
            </h2>
            <p className="mt-1 max-w-[62ch] text-pretty text-quiet">
              For every article with the word, the index keeps how often it occurs and where. The strips show those places from the
              first word of the article to the last. Most occurrences first.
            </p>
          </div>
          <Button as={Link} to={searchPath({ query: data.word })}>
            Search for {data.word} <ArrowRight aria-hidden />
          </Button>
        </div>
        <ol className="border-b border-rule">
          {data.postings.map((posting, index) => (
            <Posting key={posting.doc_id} posting={posting} word={data.word} order={index} />
          ))}
        </ol>
        {data.documents > data.postings.length && (
          <p className="mt-4 text-quiet">and {plural(data.documents - data.postings.length, "more article")}.</p>
        )}
      </section>
    </div>
  );
}

/** From what was typed to what is stored: the same steps every article went through. */
function Journey({ data }) {
  const steps = [
    { label: "You typed", value: data.text },
    { label: "Lower case, no accents", value: data.word },
    { label: "Stem, as stored", value: data.stem },
  ];
  return (
    <section aria-label="From the word to the stored stem">
      <ol className="flex flex-wrap items-center gap-x-4 gap-y-4">
        {steps.map((step, index) => (
          <motion.li
            key={step.label}
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, delay: index * 0.12, ease: EASE }}
            className="flex items-center gap-4"
          >
            {index > 0 && <ArrowRight className="size-5 text-quiet" aria-hidden />}
            <div>
              <p className="text-sm text-quiet">{step.label}</p>
              <p
                className={`title text-3xl ${index === steps.length - 1 ? "hl px-2" : ""}`}
                style={index === steps.length - 1 ? inkStyle(0) : undefined}
              >
                {step.value}
              </p>
            </div>
          </motion.li>
        ))}
      </ol>
      {data.spellings.length > 1 && (
        <p className="mt-5 text-quiet">
          The same entry holds every form with this stem:{" "}
          <span className="font-semibold text-ink">{data.spellings.join(", ")}</span>.
        </p>
      )}
    </section>
  );
}

function Figure({ order, value, label }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.15 + order * 0.07, ease: EASE }}
    >
      <dd className="display text-5xl tabular-nums">{value}</dd>
      <dt className="mt-2 text-[15px] text-pretty text-quiet">{label}</dt>
    </motion.div>
  );
}

function Posting({ posting, word, order }) {
  return (
    <motion.li
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: Math.min(order, 8) * 0.04, ease: EASE }}
      className="grid grid-cols-1 items-center gap-x-8 gap-y-3 border-t border-rule py-5 md:grid-cols-[minmax(0,18rem)_1fr_6rem]"
    >
      <div className="min-w-0">
        <Link to={documentPath(posting.doc_id, { query: word, mode: "normal" })} className="title block truncate text-xl hover:underline">
          {posting.title}
        </Link>
        <p className="text-sm text-quiet">
          Document {posting.doc_id} · {plural(posting.length, "indexed word")}
        </p>
      </div>
      <Places positions={posting.positions} span={posting.span} />
      <p className="text-right tabular-nums md:text-right">
        <span className="title block text-2xl">{formatNumber(posting.tf)}</span>
        <span className="text-sm text-quiet">{posting.tf === 1 ? "time" : "times"}</span>
      </p>
    </motion.li>
  );
}

/** Where in the article the word stands, one tick per occurrence. */
function Places({ positions, span }) {
  return (
    <svg viewBox="0 0 1000 40" preserveAspectRatio="none" className="h-10 w-full" style={inkStyle(0)} aria-hidden>
      <line x1="0" x2="1000" y1="20" y2="20" className="stroke-rule" strokeWidth="1" vectorEffect="non-scaling-stroke" />
      {positions.map((position) => {
        const x = (position / Math.max(1, span)) * 1000;
        return <line key={position} x1={x} x2={x} y1="6" y2="34" stroke="var(--hl-text)" strokeWidth="2" vectorEffect="non-scaling-stroke" />;
      })}
    </svg>
  );
}
