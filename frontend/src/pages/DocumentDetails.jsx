import { memo, useEffect, useMemo, useRef } from "react";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowUpRight, ChevronDown, ChevronUp } from "lucide-react";
import { Link, useNavigate, useOutletContext, useParams, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button.jsx";
import { ErrorMessage } from "../components/ErrorMessage.jsx";
import { Credit } from "../components/Footer.jsx";
import { Nearby } from "../components/Nearby.jsx";
import { Passage, Word } from "../components/Passage.jsx";
import { Rail } from "../components/Rail.jsx";
import { ScoreParts } from "../components/ResultCard.jsx";
import { ScoreButton } from "../components/ScoreExplainer.jsx";
import { scrollBehavior, useMarks } from "../hooks/useMarks.js";
import { useDocument } from "../hooks/useSearch.js";
import { useStage } from "../stage/store.js";
import { isNotFound } from "../services/searchService.js";
import { formatNumber, formatScore, plural, readableUrl, safeUrl } from "../utils/formatters.js";
import { readAddress, searchPath, validate } from "../utils/query.js";
import { NotFound } from "./NotFound.jsx";

export function DocumentDetails() {
  const { docId } = useParams();
  const [params] = useSearchParams();
  const address = readAddress(params);
  // A pattern that a search refuses (an address such as ?q=*&mode=wildcard) opens the article unmarked.
  const { query, mode } = address.query && validate(address.query, address.mode) ? { query: "", mode: "normal" } : address;
  const hit = Math.floor(Number(params.get("hit"))) || 0;
  const { data, error, stale, retry } = useDocument(docId, { query, mode });
  const { setReading } = useOutletContext();

  useEffect(() => {
    if (data && !stale) setReading({ query, mode, tokens: data.tokens });
  }, [data, stale, query, mode, setReading]);

  if (isNotFound(error)) return <NotFound title="There is no such document" />;
  return (
    <>
      <Standpoint query={query} mode={mode} docId={Number(docId)} data={stale ? undefined : data} />
      {error ? (
        <main className="pointer-events-auto mx-auto max-w-3xl px-4 pt-[42svh] pb-12 sm:px-8">
          <ErrorMessage error={error} onRetry={retry} />
        </main>
      ) : !data || stale ? (
        <main className="flex min-h-[calc(76svh-var(--bar))] items-end px-5 pb-8 sm:px-10">
          <p role="status" className="animate-settle text-lg [animation-delay:200ms]">
            Opening the document
          </p>
        </main>
      ) : (
        <Reader key={`${docId}/${mode}/${query}`} data={data} query={query} mode={mode} hit={hit} />
      )}
    </>
  );
}

/** Brings this article's page forward. */
function Standpoint({ query, mode, docId, data }) {
  const pages = useMemo(() => [{ doc_id: docId, title: data?.title ?? "", passage: data?.opening }], [docId, data]);
  useStage({ view: "document", query, mode, pages });
  return null;
}

function Reader({ data, query, mode, hit }) {
  const article = useRef(null);
  const step = useMarks(article, hit);
  const navigate = useNavigate();
  const url = safeUrl(data.url);
  const headings = data.sections.flatMap((section, index) => (section.heading ? [{ index, title: section.heading }] : []));
  const marked = data.matched_words.length > 0;

  function goBack(event) {
    // React Router numbers its history entries; above 0 means there is a page of ours to return to.
    if (event.ctrlKey || event.metaKey || event.shiftKey || !window.history.state?.idx) return;
    event.preventDefault();
    void navigate(-1);
  }

  return (
    <main>
      <title>{`${data.title} – Recto`}</title>
      <header className="flex min-h-[calc(76svh-var(--bar))] flex-col items-start justify-end px-5 pb-10 sm:px-12 lg:justify-center lg:pb-24">
        {query && (
          <Link
            to={searchPath({ query, mode })}
            onClick={goBack}
            className="no-print glass pointer-events-auto mb-6 inline-flex items-center gap-2 rounded-full px-4 py-2 text-[15px] font-semibold hover:text-accent"
          >
            <ArrowLeft className="size-4" aria-hidden /> Back to results
          </Link>
        )}
        <motion.h1
          initial={{ opacity: 0, y: 26 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.2, 0.7, 0.2, 1] }}
          className="display text-[clamp(2.6rem,6vw,6rem)] lg:max-w-[52vw] wrap-break-word"
        >
          {data.title}
        </motion.h1>
        {marked && (
          <motion.ul
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.15, ease: [0.2, 0.7, 0.2, 1] }}
            aria-label="The search in this article"
            className="over-stage mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 text-lg"
          >
            {data.parts.map((part) => (
              <li key={part.group} className="flex items-baseline gap-2">
                <Word group={part.group}>{data.groups[part.group].label.toLowerCase()}</Word>
                <span className="tabular-nums">{plural(part.hits, "time")}</span>
              </li>
            ))}
          </motion.ul>
        )}
      </header>

      <div className="pointer-events-auto relative rounded-t-[2rem] border-t border-rule bg-paper">
        <div className="relative z-21 flex flex-wrap items-center gap-x-6 gap-y-3 px-5 pt-7 text-[15px] text-quiet sm:px-10">
          {data.score !== undefined && (
            <span>
              Score{" "}
              <ScoreButton
                docId={data.doc_id}
                title={data.title}
                reading={{ query, mode }}
                aria-label={`Score ${formatScore(data.score)}. Show how it is calculated`}
                className="title text-xl text-ink decoration-quiet decoration-dotted decoration-2 underline-offset-6 hover:underline"
              >
                {formatScore(data.score)}
              </ScoreButton>
            </span>
          )}
          <span>Document {data.doc_id}</span>
          <span>{plural(data.length, "word")}</span>
          {url && (
            <>
              <a href={url} target="_blank" rel="noreferrer" className="max-w-full truncate hover:text-ink hover:underline">
                {readableUrl(data.url)}
              </a>
              <Button as="a" href={url} target="_blank" rel="noreferrer" className="sm:ml-auto">
                Open the original page <ArrowUpRight aria-hidden />
              </Button>
            </>
          )}
        </div>
        {marked && <Rail article={article} groups={data.groups.length} />}

        <div className="grid gap-x-16 px-5 pt-8 pb-32 sm:px-10 xl:grid-cols-[minmax(0,46rem)_21rem] xl:justify-between">
          <div className="min-w-0">
            {marked && (
              <section aria-label="Words found" className="mb-9 text-[15px] xl:hidden">
                <MatchedWords words={data.matched_words} limit={12} />
              </section>
            )}
            <article ref={article} className="reading font-serif text-[19px] leading-[1.7]">
              <Text sections={data.sections} />
            </article>
            <Nearby docId={data.doc_id} reading={{ query, mode }} />
            <Credit className="mt-12" />
          </div>

          <aside className="no-print hidden xl:block">
            <div className="sticky top-[calc(var(--bar)+5.5rem)] flex max-h-[calc(100dvh-var(--bar)-6rem)] scroll-soft flex-col gap-8 overflow-y-auto pb-8 text-[15px]">
              {marked && (
                <>
                  <section aria-label="Matches">
                    <Steppers data={data} step={step} />
                    <p className="mt-2 text-sm text-quiet">Press n for the next match and p for the one before.</p>
                  </section>
                  <section>
                    <h2 className="title mb-3 text-lg">How the score adds up</h2>
                    <ScoreParts parts={data.parts} groups={data.groups} className="flex flex-col gap-2" />
                    <ScoreButton
                      docId={data.doc_id}
                      title={data.title}
                      reading={{ query, mode }}
                      className="mt-4 w-full rounded-full bg-wash px-4 py-2.5 text-[15px] font-semibold transition-colors hover:bg-rule"
                    >
                      Show the calculation
                    </ScoreButton>
                  </section>
                  <section>
                    <h2 className="title mb-3 text-lg">Words found</h2>
                    <MatchedWords words={data.matched_words} limit={40} />
                  </section>
                </>
              )}
              {headings.length > 1 && (
                <nav aria-label="Sections">
                  <h2 className="title mb-2 text-lg">Sections</h2>
                  <ul className="leading-snug">
                    {headings.map(({ index, title }) => (
                      <li key={index}>
                        <button
                          type="button"
                          onClick={() => document.getElementById(`section-${index}`)?.scrollIntoView({ behavior: scrollBehavior() })}
                          className="w-full py-1 text-left text-quiet hover:text-ink"
                        >
                          {title}
                        </button>
                      </li>
                    ))}
                  </ul>
                </nav>
              )}
            </div>
          </aside>
        </div>
      </div>

      {marked && (
        <div className="no-print glass pointer-events-auto fixed right-3 bottom-3 left-3 z-25 scroll-soft max-h-36 overflow-y-auto rounded-3xl px-5 text-[15px] xl:hidden">
          <Steppers data={data} step={step} />
        </div>
      )}
    </main>
  );
}

function MatchedWords({ words, limit }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-2">
      {words.slice(0, limit).map(({ word, group, count }) => (
        <li key={word}>
          <Word group={group}>{word}</Word> <span className="text-quiet tabular-nums">{formatNumber(count)}</span>
        </li>
      ))}
      {words.length > limit && <li className="text-quiet">and {formatNumber(words.length - limit)} more</li>}
    </ul>
  );
}

const Text = memo(function Text({ sections }) {
  if (sections.length === 0) return <p>This document has no text.</p>;
  return sections.map((section, index) => (
    <section key={index} id={`section-${index}`} className="scroll-mt-[calc(var(--bar)+6rem)]">
      {section.heading && (
        <h2 className="title mt-14 mb-4 font-sans text-3xl wrap-break-word">
          {section.heading_runs ? <Passage runs={section.heading_runs} /> : section.heading}
        </h2>
      )}
      {section.paragraphs.map((runs, number) => (
        <p key={number} className="mb-5 text-pretty wrap-break-word">
          <Passage runs={runs} />
        </p>
      ))}
    </section>
  ));
});

/** Buttons that jump from match to match, for each query word. */
function Steppers({ data, step }) {
  return (
    <ul>
      {data.groups.map((group, number) => {
        const hits = data.parts.find((part) => part.group === number)?.hits ?? 0;
        return (
          <li key={group.label} className="flex items-center gap-2 border-b border-rule py-1 max-xl:last:border-0">
            <span className="min-w-0 flex-1 truncate">
              <Word group={number}>{group.label.toLowerCase()}</Word>
            </span>
            <span className="text-quiet tabular-nums" data-hits>
              {plural(hits, "time")}
            </span>
            <Button variant="plain" size="icon" disabled={!hits} aria-label={`Previous ${group.label}`} onClick={() => step(-1, number)}>
              <ChevronUp aria-hidden />
            </Button>
            <Button variant="plain" size="icon" disabled={!hits} aria-label={`Next ${group.label}`} onClick={() => step(1, number)}>
              <ChevronDown aria-hidden />
            </Button>
          </li>
        );
      })}
    </ul>
  );
}
