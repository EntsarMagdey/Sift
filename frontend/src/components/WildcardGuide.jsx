import { Link } from "react-router-dom";
import { searchPath } from "../utils/query.js";

const PATTERNS = [
  { pattern: "comput*", meaning: "words that start with comput" },
  { pattern: "*ing", meaning: "words that end in ing" },
  { pattern: "te?t", meaning: "te, any one letter, t" },
];

/** The three kinds of pattern, each a working example. */
export function WildcardGuide({ className = "" }) {
  return (
    <ul className={className}>
      {PATTERNS.map(({ pattern, meaning }) => (
        <li key={pattern}>
          <Link to={searchPath({ query: pattern, mode: "wildcard" })} className="link">
            {pattern}
          </Link>{" "}
          <span className="text-quiet">{meaning}</span>
        </li>
      ))}
    </ul>
  );
}
