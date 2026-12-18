import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Stage } from "./scene.js";
import { useStageState } from "./store.js";
import { useTheme } from "../context/ThemeContext.jsx";
import { useResource } from "../hooks/useResource.js";
import { getArchive, getPreview } from "../services/searchService.js";
import { documentPath } from "../utils/query.js";

const NONE = [];

/** The archive behind every page, and the sheets that step out of it. */
export default function StageView() {
  const { theme } = useTheme();
  const { view, query, mode, pages: given, pointed } = useStageState();
  const navigate = useNavigate();
  const canvas = useRef(null);
  const tip = useRef(null);
  const open = useRef(null);
  const [stage, setStage] = useState(null);
  const [hovered, setHovered] = useState(null);

  const archive = useResource("archive", getArchive).data;
  const key = query ? `preview/${mode}/${query.toLowerCase()}` : null;
  const { data: preview } = useResource(key, (signal) => getPreview({ query, mode }, signal));
  const matches = query ? preview?.matches : NONE;
  const pages = given ?? (query ? preview?.pages : NONE);

  useEffect(() => {
    open.current = (id) => void navigate(documentPath(id, { query, mode }));
  });

  useEffect(() => {
    if (!archive) return undefined;
    let made;
    try {
      made = new Stage(canvas.current, {
        places: archive.places,
        theme: document.documentElement.dataset.theme === "light" ? "light" : "dark",
        onOpen: (id) => open.current(id),
        onHover: (id, x, y) => {
          setHovered(id);
          tip.current.style.transform = `translate(${Math.min(x + 18, window.innerWidth - 300)}px, ${y + 18}px)`;
        },
      });
    } catch {
      return undefined; // without WebGL the pages simply have a plain background
    }
    // oxlint-disable-next-line react/set-state-in-effect -- the scene needs the canvas, so it can only exist after the first render
    setStage(made);
    return () => {
      setStage(null);
      made.dispose();
    };
  }, [archive]);

  useEffect(() => stage?.applyTheme(theme), [stage, theme]);
  useEffect(() => {
    if (!stage) return;
    stage.setView(view);
    // Further down, the page covers the stage completely.
    stage.setCovered(() => window.scrollY > window.innerHeight && (view !== "results" || window.innerWidth < 1024));
  }, [stage, view]);
  useEffect(() => {
    if (stage && matches) stage.setMatches(matches);
  }, [stage, matches]);
  useEffect(() => {
    if (!stage || !pages) return undefined;
    stage.setPages(pages);
    let current = true;
    const fonts = ['600 40px "Literata Variable"', '400 40px "Literata Variable"'].filter((font) => !document.fonts.check(font));
    if (fonts.length) {
      void Promise.allSettled(fonts.map((font) => document.fonts.load(font))).then(() => current && stage.reprint(pages));
    }
    return () => {
      current = false;
    };
  }, [stage, pages]);
  useEffect(() => stage?.setFront(pointed), [stage, pointed]);

  const name = hovered === null ? "" : (archive?.places.find(([id]) => id === hovered)?.[3] ?? "");

  return (
    <div className="fixed inset-0 overflow-hidden" aria-hidden data-stage={stage ? "ready" : ""}>
      <canvas ref={canvas} className="block size-full touch-pan-y" />
      <div ref={tip} className="pointer-events-none absolute top-0 left-0">
        <span className={`glass block max-w-72 truncate rounded-full px-4 py-2 text-[15px] font-medium transition-opacity ${name ? "" : "opacity-0"}`}>
          {name}
        </span>
      </div>
    </div>
  );
}
