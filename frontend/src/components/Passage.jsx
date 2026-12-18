import { inkStyle } from "../utils/inks.js";

/** Text with the query words in their colours. */
export function Passage({ runs }) {
  return runs.map((run, index) =>
    run.group === undefined || run.group === null ? (
      // The runs of a passage never change order, so their place identifies them.
      <span key={index}>{run.text}</span>
    ) : (
      <mark key={index} className="hl" style={inkStyle(run.group)} data-mark={run.mark} data-group={run.group}>
        {run.text}
      </mark>
    ),
  );
}

/** A query word as a label in its colour. */
export function Word({ group, children, className = "" }) {
  return (
    <span className={`hl px-2 py-0.5 font-semibold wrap-anywhere ${className}`} style={inkStyle(group)}>
      {children}
    </span>
  );
}
