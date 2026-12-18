import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { Link } from "react-router-dom";
import { clearHistory, forgetSearch, useHistory } from "../hooks/useHistory.js";
import { plural } from "../utils/formatters.js";
import { searchPath } from "../utils/query.js";

/** The latest searches made in this browser, each one click away from running again. */
export function SearchHistory({ className = "" }) {
  const searches = useHistory();
  if (searches.length === 0) return null;

  return (
    <section aria-labelledby="history" className={className}>
      <div className="flex items-baseline justify-between gap-4 border-b border-rule pb-3">
        <h2 id="history" className="title text-2xl">
          Recent searches
        </h2>
        <button type="button" onClick={clearHistory} className="text-[15px] font-semibold text-quiet hover:text-ink">
          Clear all
        </button>
      </div>
      <ul className="grid grid-cols-1 gap-x-12 sm:grid-cols-2">
        <AnimatePresence initial={false}>
          {searches.map((item) => (
            <motion.li
              key={`${item.mode}/${item.query.toLowerCase()}`}
              layout="position"
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="flex items-center gap-3 border-b border-rule"
            >
              <Link to={searchPath(item)} className="group flex min-w-0 flex-1 items-baseline gap-3 py-3">
                <span className="truncate text-[17px] font-semibold group-hover:underline">{item.query}</span>
                <span className="ml-auto shrink-0 text-sm text-quiet">
                  {item.mode === "wildcard" && "wildcard, "}
                  {Number.isFinite(item.results) && plural(item.results, "result")}
                </span>
              </Link>
              <button
                type="button"
                aria-label={`Forget ${item.query}`}
                onClick={() => forgetSearch(item)}
                className="grid size-8 shrink-0 place-items-center text-quiet hover:text-ink"
              >
                <X className="size-4" aria-hidden />
              </button>
            </motion.li>
          ))}
        </AnimatePresence>
      </ul>
    </section>
  );
}
