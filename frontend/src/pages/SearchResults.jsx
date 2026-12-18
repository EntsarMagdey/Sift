import { useEffect, useMemo } from "react";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { Link, useNavigate, useNavigationType, useOutletContext, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button.jsx";
import { ErrorMessage } from "../components/ErrorMessage.jsx";
import { Credit, Footer } from "../components/Footer.jsx";
import { Loading } from "../components/Loading.jsx";
import { QuerySummary } from "../components/QuerySummary.jsx";
import { ResultCard } from "../components/ResultCard.jsx";
import { SearchBar } from "../components/SearchBar.jsx";
import { SearchHistory } from "../components/SearchHistory.jsx";
import { WildcardGuide } from "../components/WildcardGuide.jsx";
import { rememberSearch } from "../hooks/useHistory.js";
import { useSearch, useSearchBox } from "../hooks/useSearch.js";
import { useStage } from "../stage/store.js";
import { formatDuration, formatNumber, plural } from "../utils/formatters.js";
import { correctSearch, documentPath, readAddress, searchPath, SORTS, validate } from "../utils/query.js";

export function SearchResults() {
  const [params] = useSearchParams();
  const address = readAddress(params);
  // A pattern typed into the address bar may be unusable; explain it instead of asking the server.
  const problem = address.query ? validate(address.query, address.mode) : "";

  if (!address.query) return <EmptySearch />;
  if (problem) return <InvalidSearch address={address} problem={problem} />;
  return <FoundResults address={address} />;
}

/** The list, with the pages standing beside it. On a phone they stand above the list. */
function Column({ children, ...props }) {
  return (
    <main className="max-lg:pt-[42svh]" {...props}>
      <div aria-hidden className="fixed inset-y-0 left-0 w-[62vw] bg-linear-to-r from-paper from-78% to-transparent max-lg:hidden" />
      <div className="pointer-events-auto relative px-4 pt-6 pb-16 max-lg:min-h-[58svh] max-lg:rounded-t-[2rem] max-lg:bg-paper sm:px-8 lg:w-[min(50vw,50rem)] lg:pt-10 lg:pl-12">
        {children}
      </div>
    </main>
  );
}

function FoundResults({ address }) {
  const { data, error, stale, retry } = useSearch(address);
  const { setReading } = useOutletContext();
  // The list shows where the words occur; the pages show how the articles begin.
  const results = stale ? undefined : data?.results;
  const pages = useMemo(() => results?.map(({ doc_id, title, opening }) => ({ doc_id, title, passage: opening })), [results]);
  useStage({ view: "results", query: address.query, mode: address.mode, pages });

  useEffect(() => {
    if (!data || stale) return;
    setReading(data);
    if (data.page === 1) rememberSearch({ query: data.query, mode: data.mode, results: data.total_results });
  }, [data, stale, setReading]);

  return (
    <Column aria-busy={stale || (!data && !error)}>
      <title>{`${address.query} – Recto`}</title>
      {error ? (
        <ErrorMessage error={error} onRetry={retry} />
      ) : data ? (
        <div className={`transition-opacity delay-100 ${stale ? "pointer-events-none opacity-40" : ""}`}>
          <Results key={JSON.stringify([data.query, data.mode, data.page, data.sort])} data={data} />
        </div>
      ) : (
        <Loading />
      )}
    </Column>
  );
}

function Results({ data }) {
  const navigate = useNavigate();
  const animate = useNavigationType() !== "POP"; // going back must not replay the entrance
  const reading = { query: data.query, mode: data.mode };

  if (data.total_results === 0) return <NothingFound data={data} />;
  if (data.results.length === 0) {
    return (
      <>
        <h1 className="display mb-8 text-4xl sm:text-5xl">There are no more results</h1>
        <Button as={Link} to={searchPath(reading)}>
          Back to the first page
        </Button>
      </>
    );
  }

  return (
    <>
      <DidYouMean data={data} />
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <div>
          <h1 className="display text-5xl sm:text-6xl">{plural(data.total_results, "result")}</h1>
          <p className="mt-2.5 text-[17px] text-quiet">
            {data.mode === "wildcard" ? "Wildcard" : "Normal"} search for{" "}
            <span className="font-semibold text-ink">{data.query}</span>, {formatDuration(data.search_time)}
          </p>
        </div>
        <label className="flex items-center gap-3 text-[15px] text-quiet">
          Sort by
          <select
            value={data.sort}
            onChange={(event) => void navigate(searchPath({ ...reading, sort: event.target.value }))}
            className="h-11 rounded-full border-r-12 border-transparent bg-wash pl-4 font-medium text-ink"
          >
            {Object.entries(SORTS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="mt-5 mb-7">
        <QuerySummary data={data} />
      </div>

      <ol data-skip-to tabIndex={-1} className="border-b border-rule outline-none">
        {data.results.map((result, index) => (
          <ResultCard
            key={result.doc_id}
            result={result}
            groups={data.groups}
            reading={reading}
            order={index}
            animate={animate}
            onOpen={(docId, mark) => void navigate(documentPath(docId, reading, mark))}
          />
        ))}
      </ol>

      {data.total_pages > 1 && <Pagination data={data} reading={reading} />}
      <Credit className="mt-10" />
    </>
  );
}

function Pagination({ data, reading }) {
  const path = (page) => searchPath({ ...reading, sort: data.sort, page });
  const last = data.total_pages;
  const near = [1, data.page - 1, data.page, data.page + 1, last].filter((page) => page >= 1 && page <= last);
  const pages = [...new Set(near)];

  return (
    <nav aria-label="Result pages" className="mt-8 flex flex-wrap items-center gap-2 text-[15px] tabular-nums">
      {data.page > 1 && (
        <Button as={Link} to={path(data.page - 1)} rel="prev" variant="quiet">
          <ArrowLeft aria-hidden /> Previous
        </Button>
      )}
      <ul className="flex items-center max-sm:hidden">
        {pages.map((page, index) => (
          <li key={page} className="flex items-center">
            {index > 0 && page - pages[index - 1] > 1 && <span className="px-2 text-quiet">…</span>}
            <Link
              to={path(page)}
              aria-current={page === data.page ? "page" : undefined}
              aria-label={`Page ${page}`}
              className="grid h-11 min-w-11 place-items-center rounded-full px-2 font-medium text-quiet hover:text-ink aria-[current=page]:bg-wash aria-[current=page]:text-ink"
            >
              {formatNumber(page)}
            </Link>
          </li>
        ))}
      </ul>
      <span className="px-3 text-quiet sm:hidden">
        Page {formatNumber(data.page)} of {formatNumber(last)}
      </span>
      {data.page < last && (
        <Button as={Link} to={path(data.page + 1)} rel="next">
          Next <ArrowRight aria-hidden />
        </Button>
      )}
    </nav>
  );
}

/** One click to the same search with the misspelt words corrected. */
function DidYouMean({ data }) {
  const pieces = correctSearch(data);
  if (!pieces) return null;
  const query = pieces.map((piece) => piece.text).join("");
  return (
    <motion.p
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="mb-7 text-2xl text-quiet"
    >
      Did you mean{" "}
      <Link to={searchPath({ query, mode: data.mode })} className="title text-ink decoration-2 underline-offset-6 hover:underline">
        {pieces.map((piece, index) =>
          piece.fixed ? (
            <em key={index} className="font-bold not-italic underline decoration-accent decoration-2 underline-offset-6">
              {piece.text}
            </em>
          ) : (
            <span key={index}>{piece.text}</span>
          ),
        )}
      </Link>
      ?
    </motion.p>
  );
}

function NothingFound({ data }) {
  const plain = data.query.replace(/[*?]+/g, "").trim();
  return (
    <>
      <DidYouMean data={data} />
      <h1 className="display mb-7 text-4xl sm:text-5xl">Nothing found</h1>
      <QuerySummary data={data} />
      {data.mode === "wildcard" && plain && (
        <p className="mt-6 text-[17px]">
          <Link to={searchPath({ query: plain })} className="link">
            Search for {plain} as normal words
          </Link>
        </p>
      )}
    </>
  );
}

function InvalidSearch({ address, problem }) {
  useStage({ view: "archive" });
  return (
    <Column>
      <title>Unusable pattern – Recto</title>
      <h1 className="display text-4xl sm:text-5xl">This pattern can't be searched</h1>
      <p role="alert" className="mt-6 mb-8 text-lg">
        {problem}
      </p>
      <WildcardGuide className="flex flex-col gap-2 text-[17px]" />
      {/[\p{L}\p{N}]/u.test(address.query) && (
        <p className="mt-8 text-[17px]">
          <Link to={searchPath({ query: address.query })} className="link">
            Search for {address.query} as normal words
          </Link>
        </p>
      )}
    </Column>
  );
}

/** /search without a query: the search box, how patterns work and the latest searches. */
function EmptySearch() {
  const box = useSearchBox();
  useStage({ view: "archive" });
  return (
    <>
      <main className="px-4 pt-[16svh] sm:px-8">
        <title>Search – Recto</title>
        <h1 className="display mb-10 text-center text-5xl sm:text-7xl">What are you looking for?</h1>
        <div className="glass pointer-events-auto mx-auto max-w-4xl rounded-[2rem] p-3 sm:rounded-full sm:pl-5">
          <SearchBar box={box} size="hero" autoFocus />
        </div>
        <div className="glass pointer-events-auto mx-auto mt-6 mb-24 max-w-4xl rounded-[2rem] p-7 sm:p-10">
          <div className="grid gap-x-14 gap-y-9 md:grid-cols-2">
            <section>
              <h2 className="title mb-3 text-2xl">Normal search</h2>
              <p className="text-[17px] leading-relaxed text-pretty">
                Finds articles with at least one of your words, in any of their forms: computer also finds computers and computing.
                Articles that use your words most, and the rarest of them, come first.
              </p>
            </section>
            <section>
              <h2 className="title mb-3 text-2xl">Wildcard search</h2>
              <p className="mb-3 text-[17px] leading-relaxed text-pretty">
                An asterisk stands for any letters, or none. A question mark stands for exactly one.
              </p>
              <WildcardGuide className="flex flex-col gap-1.5 text-[17px]" />
            </section>
          </div>
          <SearchHistory className="mt-10" />
        </div>
      </main>
      <Footer />
    </>
  );
}
