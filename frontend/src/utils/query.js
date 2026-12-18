export const MAX_QUERY = 200;

// The letters the project's tokenizer indexes (indexing/tokenizer.py): Latin ones, accented ones
// included, and digits. Accents are removed when words are stored, so café and cafe meet.
const BASE = "a-z0-9\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f";
const LATIN = `${BASE}\u0300-\u036f`;
const ONLY_INDEXED = new RegExp(`^[${LATIN}*?]+$`, "iu");
const A_LETTER = new RegExp(`[${BASE}]`, "iu");
/** Text made only of indexed letters and wildcard signs, with at least one letter. */
export const indexable = (text) => ONLY_INDEXED.test(text) && A_LETTER.test(text);
export const SORTS = { relevance: "Relevance", title: "Title, A to Z", longest: "Longest first", shortest: "Shortest first" };

const pieces = (text, mode) => [...text.matchAll(mode === "wildcard" ? /[\p{L}\p{N}_*?]+/gu : /[\p{L}\p{N}_]+/gu)];

/** "comput*" and "te?t" are patterns; the question mark in "what is gravity?" is punctuation. */
export function looksLikePattern(text) {
  const found = pieces(text, "wildcard").map((match) => match[0]);
  return found.some((piece) => piece.includes("*") || /\?./.test(piece) || (found.length === 1 && /.\?$/.test(piece)));
}

/** What is wrong with a search, in words, or "". The server checks patterns again. */
export function validate(text, mode) {
  if (!text.trim()) return "Type a word to search for.";
  if (mode !== "wildcard") return "";
  const patterns = pieces(text, "wildcard").map((match) => match[0]).filter((piece) => /[*?]/.test(piece));
  if (patterns.length === 0) return "A wildcard search needs * for any letters or ? for exactly one, as in comput* or te?t.";
  for (const pattern of patterns) {
    if (/^[*?]+$/.test(pattern)) return `${pattern} would match every word. Add at least one letter.`;
    if (!indexable(pattern)) return `${pattern} has letters the index doesn't hold. Use Latin letters, digits, * and ?.`;
  }
  return "";
}

/** Patterns such as *a fit nearly every article, so showing them while typing only costs time. */
export const worthPreviewing = (text, mode) =>
  mode !== "wildcard" || pieces(text, mode).every(([piece]) => !/[*?]/.test(piece) || piece.replace(/[*?]/g, "").length > 1);

/** Colours the query while it is being typed. The server's own reading replaces it after a search. */
export function readQuery(text, mode, stopWords) {
  const groups = new Map();
  return pieces(text, mode).map((match) => {
    const word = match[0].toLowerCase();
    const token = { text: match[0], start: match.index, end: match.index + match[0].length, status: "term" };
    if (stopWords.has(word)) return { ...token, status: "stopword" };
    if (!indexable(word)) return { ...token, status: "unsupported" };
    if (!groups.has(word)) groups.set(word, groups.size);
    return { ...token, group: groups.get(word) };
  });
}

/** The word at the end of the text, or "" after a space. */
export function lastPiece(text, mode) {
  const last = pieces(text, mode).at(-1);
  return last && last.index + last[0].length === text.length ? last[0] : "";
}

export const replaceToken = (text, token, replacement) =>
  text.slice(0, token.start) + replacement + text.slice(token.end);

/**
 * The search with every word the index lacks replaced by the closest word it has, as pieces
 * { text, fixed }, or null when nothing needs fixing.
 */
export function correctSearch(data) {
  const fixes = data.tokens
    .filter((token) => token.status === "term" && data.groups[token.group]?.documents === 0 && data.groups[token.group].suggestions.length > 0)
    .toSorted((a, b) => a.start - b.start);
  if (fixes.length === 0) return null;
  const parts = [];
  let at = 0;
  for (const token of fixes) {
    if (token.start < at) continue;
    parts.push({ text: data.query.slice(at, token.start), fixed: false });
    parts.push({ text: data.groups[token.group].suggestions[0], fixed: true });
    at = token.end;
  }
  parts.push({ text: data.query.slice(at), fixed: false });
  return parts.filter((piece) => piece.text);
}

export function searchPath({ query, mode = "normal", page = 1, sort = "relevance" }) {
  const params = new URLSearchParams({ q: query });
  if (mode !== "normal") params.set("mode", mode);
  if (sort !== "relevance") params.set("sort", sort);
  if (page > 1) params.set("page", String(page));
  return `/search?${params}`;
}

export function documentPath(docId, { query, mode }, mark) {
  const params = new URLSearchParams();
  if (query) params.set("q", query);
  if (mode === "wildcard") params.set("mode", mode);
  if (mark !== undefined) params.set("hit", String(mark + 1));
  return `/document/${docId}${params.size ? `?${params}` : ""}`;
}

/** The search described by an address, with anything unusable replaced by its default. */
export function readAddress(params) {
  return {
    query: (params.get("q") ?? "").trim().slice(0, MAX_QUERY),
    mode: params.get("mode") === "wildcard" ? "wildcard" : "normal",
    page: Math.min(1_000_000, Math.max(1, Math.floor(Number(params.get("page"))) || 1)),
    sort: Object.hasOwn(SORTS, params.get("sort") ?? "") ? params.get("sort") : "relevance",
  };
}
