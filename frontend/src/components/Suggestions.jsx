import { useResource } from "../hooks/useResource.js";
import { getDirectory } from "../services/searchService.js";
import { formatNumber, plural } from "../utils/formatters.js";
import { indexable } from "../utils/query.js";

const SHOWN = 7;
const STEPS = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };

function moveFocus(event) {
  if (!STEPS[event.key]) return;
  event.preventDefault();
  const buttons = [...event.currentTarget.querySelectorAll("button")];
  buttons[buttons.indexOf(document.activeElement) + STEPS[event.key]]?.focus();
}

/** Words of the index that fit what is being typed, the most widespread ones. */
export function Suggestions({ piece, onPick, firstWord }) {
  const typed = piece.toLowerCase();
  const pattern = /[*?]/.test(typed);
  const usable = indexable(typed);
  const asked = pattern ? typed : `${typed}*`;
  const { data } = useResource(usable ? `directory/${asked}` : null, (signal) => getDirectory(asked, SHOWN, signal));
  if (!usable || !data) return null;

  const words = data.entries.toSorted((a, b) => b.documents - a.documents);
  const more = data.matches - words.length;

  return (
    <div
      role="group"
      aria-label="Words in the index"
      className="flex flex-wrap items-center gap-x-1.5 gap-y-1.5 text-[15px]"
      onKeyDown={moveFocus}
    >
      {words.map(({ word, documents }, index) => (
        <button
          key={word}
          ref={index === 0 ? firstWord : undefined}
          type="button"
          tabIndex={-1}
          onClick={() => onPick(word)}
          aria-label={`${word}, in ${plural(documents, "article")}`}
          className="rounded-full bg-wash px-3 py-1 font-medium transition-colors hover:bg-accent hover:text-on-accent focus-visible:bg-accent focus-visible:text-on-accent"
        >
          {word} <span className="text-[13px] tabular-nums opacity-75">{formatNumber(documents)}</span>
        </button>
      ))}
      {data.matches === 0 && <span className="text-quiet">No word in the index fits {piece}</span>}
      {more > 0 && <span className="px-1 text-quiet">and {formatNumber(more)} more</span>}
    </div>
  );
}
