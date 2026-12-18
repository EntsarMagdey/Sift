import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useResource } from "./useResource.js";
import { getDocument, getPassages, search } from "../services/searchService.js";
import { looksLikePattern, searchPath, validate } from "../utils/query.js";

/** The results of one page of a search. */
export function useSearch({ query, mode, page, sort }) {
  const key = query ? JSON.stringify(["search", query, mode, page, sort]) : null;
  return useResource(key, (signal) => search({ query, mode, page, sort }, signal));
}

const documentKey = (docId, { query, mode }) => JSON.stringify(["document", String(docId), query, mode]);

export function useDocument(docId, reading) {
  return useResource(documentKey(docId, reading), (signal) => getDocument(docId, reading, signal));
}

export function usePassages(docId, { query, mode }, wanted) {
  const key = wanted ? JSON.stringify(["passages", docId, query, mode]) : null;
  return useResource(key, (signal) => getPassages(docId, { query, mode }, signal)).data;
}

/**
 * The state of a search box: text, mode and what is wrong with them.
 * The mode follows the text (typing * means a pattern) until the visitor picks one.
 */
export function useSearchBox(initial = { query: "", mode: "normal" }) {
  const [text, setTextState] = useState(initial.query);
  const [mode, setModeState] = useState(initial.mode);
  const [picked, setPicked] = useState(false);
  const [problem, setProblem] = useState("");
  const navigate = useNavigate();

  function setText(value) {
    setTextState(value);
    setProblem("");
    if (!value) setPicked(false);
    if (!picked || !value) setModeState(looksLikePattern(value) ? "wildcard" : "normal");
  }

  function setMode(value) {
    setModeState(value);
    setPicked(true);
    setProblem("");
  }

  /** Returns false, with `problem` set, when there is nothing that can be searched. */
  function submit(query = text, searchMode = mode) {
    const found = validate(query, searchMode);
    setProblem(found);
    if (found) return false;
    void navigate(searchPath({ query: query.trim(), mode: searchMode }));
    return true;
  }

  return { text, setText, mode, setMode, problem, submit };
}
