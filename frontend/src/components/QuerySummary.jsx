import { useState } from "react";
import { Link } from "react-router-dom";
import { Word } from "./Passage.jsx";
import { formatNumber, plural } from "../utils/formatters.js";
import { replaceToken, searchPath } from "../utils/query.js";

/** What the search engine made of each word of the query. */
export function QuerySummary({ data }) {
  const skipped = (status) => [
    ...new Set(data.tokens.filter((token) => token.status === status).map((token) => token.text)),
  ];
  const common = skipped("stopword");
  const unsupported = skipped("unsupported");

  return (
    <ul className="flex max-w-5xl flex-col gap-2.5 text-base leading-relaxed">
      {data.groups.map((group, number) => (
        <li key={group.label}>
          <Word group={number} className="mr-1.5">
            {group.label.toLowerCase()}
          </Word>{" "}
          {group.documents === 0 ? (
            <Missing group={group} number={number} data={data} />
          ) : (
            <Found key={data.query} group={group} />
          )}
        </li>
      ))}
      {common.length > 0 && (
        <li className="text-quiet">
          {common.join(", ")}: skipped, because {common.length === 1 ? "this word is" : "these words are"} too common to tell articles apart.
        </li>
      )}
      {unsupported.length > 0 && (
        <li className="text-quiet">
          {unsupported.join(", ")}: can't be searched, because the index only holds the letters a to z and digits.
        </li>
      )}
    </ul>
  );
}

function Found({ group }) {
  const [open, setOpen] = useState(false);
  const pattern = group.kind === "pattern";
  const others = group.words.filter((word) => word !== group.label.toLowerCase());
  const shown = open ? others : others.slice(0, pattern ? 10 : 4);
  const hidden = group.word_count - (group.words.length - others.length) - shown.length;

  return (
    <span>
      {plural(group.documents, "article")}
      {shown.length > 0 && (
        <span className="text-quiet">
          , {pattern ? "matching" : "also counting"} {shown.join(", ")}
          {hidden > 0 &&
            (shown.length < others.length ? (
              <>
                {" "}
                <button type="button" onClick={() => setOpen(true)} className="link text-ink">
                  and {formatNumber(hidden)} more
                </button>
              </>
            ) : (
              ` and ${formatNumber(hidden)} more`
            ))}
        </span>
      )}
    </span>
  );
}

function Missing({ group, number, data }) {
  const token = data.tokens.find((item) => item.group === number);
  if (group.kind === "pattern") return <span>fits no word in the index.</span>;
  return (
    <span>
      isn't in any article.
      {group.suggestions.length > 0 && (
        <>
          {" "}
          Did you mean{" "}
          {group.suggestions.map((word, index) => (
            <span key={word}>
              {index > 0 && (index === group.suggestions.length - 1 ? " or " : ", ")}
              <Link to={searchPath({ query: replaceToken(data.query, token, word), mode: data.mode })} className="link">
                {word}
              </Link>
            </span>
          ))}
          ?
        </>
      )}
    </span>
  );
}
