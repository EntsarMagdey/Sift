/** Every request to the Python search engine goes through this file. */
import axios from "axios";

const api = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL ?? ""}/api`,
  timeout: 30_000,
});

const body = (response) => response.data;

export const getStats = (signal) => api.get("/stats", { signal }).then(body);

export const reloadCollection = () => api.post("/reload").then(body);

/** mode is "normal" or "wildcard". A pattern is sent exactly as it was typed; Python does the matching. */
export function search({ query, mode, page, sort }, signal) {
  return mode === "wildcard"
    ? api.post("/search/wildcard", { pattern: query, page, sort }, { signal }).then(body)
    : api.post("/search", { query, page, sort }, { signal }).then(body);
}

export const getDocument = (docId, { query, mode }, signal) =>
  api.get(`/documents/${encodeURIComponent(docId)}`, { params: { q: query, mode }, signal }).then(body);

export const getPassages = (docId, { query, mode }, signal) =>
  api.get(`/documents/${docId}/passages`, { params: { q: query, mode }, signal }).then((response) => response.data.items);

export const getDirectory = (typed, limit, signal) =>
  api.get("/directory", { params: { q: typed, limit }, signal }).then(body);

/** Where every article stands in the archive, and the matches for a query that is still being typed. */
export const getArchive = (signal) => api.get("/archive", { signal }).then(body);
export const getPreview = ({ query, mode }, signal) => api.get("/preview", { params: { q: query, mode }, signal }).then(body);

/** Every number in a document's score for a search, term by term. */
export const getScore = (docId, { query, mode }, signal) =>
  api.get(`/documents/${docId}/score`, { params: { q: query, mode }, signal }).then(body);

/** What the inverted index holds for one word. */
export const getTerm = (word, signal) => api.get(`/terms/${encodeURIComponent(word)}`, { signal }).then(body);

export const explainText = (text, signal) => api.get("/explain", { params: { text }, signal }).then(body);

/** 404, or 422 for an address such as /document/abc. */
export const isNotFound = (error) => [404, 422].includes(error?.response?.status);

export function describeError(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (error?.response) return `The search server answered with an error (${error.response.status}).`;
  return "The search server isn't answering. Check that it is still running, then try again.";
}
