import { useEffect, useState } from "react";
import { Footer } from "../components/Footer.jsx";
import { Word } from "../components/Passage.jsx";
import { StatsCard } from "../components/StatsCard.jsx";
import { useStats } from "../context/StatsContext.jsx";
import { useResource } from "../hooks/useResource.js";
import { useStage } from "../stage/store.js";
import { describeError, explainText } from "../services/searchService.js";
import { formatDuration, formatNumber, formatScore } from "../utils/formatters.js";

const SENTENCE = "The computers were searching for Black Holes!";

export function About() {
  const { stats, refresh } = useStats();
  useEffect(refresh, [refresh]);
  useStage({ view: "archive" });

  return (
    <>
      <main>
        <title>About – Recto</title>
        <h1 className="display mx-auto flex min-h-[calc(64svh-var(--bar))] max-w-[12em] items-center justify-center px-5 pb-10 text-center text-[clamp(2.8rem,7vw,6.5rem)]">
          How a word finds its page
        </h1>
        <div className="pointer-events-auto rounded-t-[2rem] border-t border-rule bg-paper">
          <div className="mx-auto flex max-w-6xl flex-col gap-24 px-5 pt-16 pb-28 sm:px-10">
          <section aria-label="Preprocessing, step by step">
            <p className="max-w-[62ch] text-lg leading-relaxed text-pretty">
              Every article went through the same steps before it was stored. A search sends your words through them too, so both sides meet
              in the same form. Change the sentence and follow it.
            </p>
            <Pipeline />
          </section>

          <div className="grid grid-cols-1 gap-x-16 gap-y-20 lg:grid-cols-2">
            <section aria-labelledby="ranking" className="max-w-[60ch] text-lg leading-relaxed">
              <h2 id="ranking" className="display mb-6 text-3xl sm:text-4xl">
                How articles are ranked
              </h2>
              <p>
                For every query word, how often it occurs in the article is weighed against how rare the word is across all articles. Extra
                occurrences count for less and less, and a long article needs more of them than a short one. The parts add up to the score.
                This is TF-IDF with the term frequency of BM25:
              </p>
              <p className="my-6 rounded-3xl bg-sheet px-6 py-5 text-xl font-semibold">
                score = Σ tf·(k₁+1) / ( tf + k₁·(1 − b + b·len/avg) ) × ( ln( (N + 1) / (df + 1) ) + 1 )
              </p>
              <p className="text-quiet">
                tf is the number of occurrences in the article, len its length in indexed words and avg the average length, df the number of
                articles with the word, and N the number of articles,{" "}
                {formatNumber(stats.total_documents)}. Here k₁ = 1.2 and b = 0.75.
              </p>
            </section>
            <section aria-labelledby="hall" className="max-w-[60ch] text-lg leading-relaxed">
              <h2 id="hall" className="display mb-6 text-3xl sm:text-4xl">
                What the archive shows
              </h2>
              <p>
                Every sheet is one article. Articles that use the same words stand close together, so a whole subject shares a stretch of
                shelf.
              </p>
              <p className="mt-5">
                A search turns every matching sheet towards you. The brighter it is, the higher its score. The best ones step out, with the
                first result in front. Drag the archive to turn it, and click a sheet to open its article.
              </p>
            </section>
          </div>

          <section aria-labelledby="figures">
            <h2 id="figures" className="display mb-8 text-3xl sm:text-4xl">
              The collection in numbers
            </h2>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-9 lg:grid-cols-3 lg:gap-x-10">
              <StatsCard value={formatNumber(stats.total_documents)} label="Documents" note="English Wikipedia articles" />
              <StatsCard value={formatNumber(stats.total_words)} label="Words read" />
              <StatsCard value={formatNumber(stats.indexed_terms)} label="Indexed terms" note="different stems" />
              <StatsCard value={formatNumber(stats.postings)} label="Postings" note="one for each term in each article" />
              <StatsCard value={formatNumber(stats.total_queries)} label="Search queries" note="since the server started" />
              <StatsCard value={formatDuration(stats.average_search_time)} label="Average search time" note="measured on the server" />
            </dl>
          </section>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}

/** The project's own preprocessing, run live on a sentence. Each surviving word keeps its colour. */
function Pipeline() {
  const [text, setText] = useState(SENTENCE);
  const [settled, setSettled] = useState(text);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(text), 200);
    return () => clearTimeout(timer);
  }, [text]);
  const { data, error } = useResource(`explain/${settled}`, (signal) => explainText(settled, signal));

  const terms = data?.terms ?? [];
  const groups = new Map();
  for (const { stem } of terms) if (!groups.has(stem)) groups.set(stem, groups.size);
  const stemOf = new Map(terms.map(({ word, stem }) => [word, stem]));
  const unique = [...new Map(terms.map((term) => [term.stem, term])).values()];

  return (
    <div className="mt-8">
      <input
        type="text"
        aria-label="Sentence to follow"
        value={text}
        maxLength={200}
        spellCheck={false}
        onChange={(event) => setText(event.target.value)}
        className="title w-full rounded-3xl bg-sheet px-6 py-5 text-[clamp(1.3rem,3vw,2.5rem)]"
      />
      {error ? (
        <p role="alert" className="mt-6 text-quiet">
          {describeError(error)}
        </p>
      ) : (
        data && (
          <ol className="mt-3">
            <Step title="Split into words">
              {data.tokens.map((token, index) => (
                <span key={index}>{token}</span>
              ))}
            </Step>
            <Step title="Lower case, no punctuation">
              {data.folded.map((word, index) => (
                <span key={index}>{word}</span>
              ))}
            </Step>
            <Step title="Common words dropped">
              {data.folded.map((word, index) =>
                stemOf.has(word) ? (
                  <Word key={index} group={groups.get(stemOf.get(word))}>
                    {word}
                  </Word>
                ) : (
                  <s key={index} className="text-quiet">
                    {word}
                  </s>
                ),
              )}
            </Step>
            <Step title="Cut back to the stem">
              {terms.map(({ stem }, index) => (
                <Word key={index} group={groups.get(stem)}>
                  {stem}
                </Word>
              ))}
            </Step>
            <li className="grid grid-cols-1 gap-x-10 gap-y-3 py-5 md:grid-cols-[16rem_minmax(0,1fr)]">
              <h2 className="text-[17px] font-semibold">Looked up in the index</h2>
              {unique.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full max-w-3xl text-left text-[17px] tabular-nums">
                    <thead className="text-[15px] text-quiet">
                      <tr>
                        <th className="pb-2 font-medium">Stem</th>
                        <th className="pb-2 text-right font-medium">Articles</th>
                        <th className="pb-2 text-right font-medium">Occurrences</th>
                        <th className="pb-2 text-right font-medium">Rarity (IDF)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {unique.map(({ stem, documents, occurrences, idf }) => (
                        <tr key={stem}>
                          <td className="py-1.5">
                            <Word group={groups.get(stem)}>{stem}</Word>
                          </td>
                          <td className="py-1.5 text-right">{formatNumber(documents)}</td>
                          <td className="py-1.5 text-right">{formatNumber(occurrences)}</td>
                          <td className="py-1.5 text-right">{documents ? formatScore(idf) : "–"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-[17px] text-quiet">Nothing is left to look up.</p>
              )}
            </li>
          </ol>
        )
      )}
    </div>
  );
}

function Step({ title, children }) {
  return (
    <li className="grid gap-x-10 gap-y-2 border-b border-rule py-5 md:grid-cols-[16rem_minmax(0,1fr)]">
      <h2 className="text-[17px] font-semibold">{title}</h2>
      <p className="flex min-h-8 flex-wrap items-baseline gap-x-4 gap-y-2 text-xl font-semibold wrap-anywhere">{children}</p>
    </li>
  );
}
