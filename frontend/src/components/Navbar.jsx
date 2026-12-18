import { AnimatePresence, motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { SearchBar } from "./SearchBar.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useSearchBox } from "../hooks/useSearch.js";

const LINKS = [
  { to: "/", label: "Home" },
  { to: "/search", label: "Search" },
  { to: "/index", label: "Index" },
  { to: "/about", label: "About" },
];

/** An article belongs to the search it was found with. */
function current(pathname) {
  if (pathname === "/") return "/";
  if (pathname.startsWith("/search") || pathname.startsWith("/document/")) return "/search";
  if (pathname.startsWith("/index")) return "/index";
  if (pathname.startsWith("/about")) return "/about";
  return null;
}

/** Whether the page has moved from its top. */
function useScrolled() {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const check = () => setScrolled(window.scrollY > 8);
    check();
    window.addEventListener("scroll", check, { passive: true });
    return () => window.removeEventListener("scroll", check);
  }, []);
  return scrolled;
}

/** `search` is the search shown on the page; with it, the bar also holds the search box. */
export function Navbar({ search, reading }) {
  const scrolled = useScrolled();
  return (
    <header
      className={`no-print pointer-events-none sticky top-0 z-30 px-3 pt-3 sm:px-5 ${search ? "" : "bar-veil"}`}
      data-bar-search={search ? "" : undefined}
      data-scrolled={scrolled ? "" : undefined}
    >
      {search ? (
        <div className="glass pointer-events-auto flex flex-wrap items-center gap-x-4 gap-y-2 rounded-[1.75rem] px-3 py-2 sm:px-4 lg:flex-nowrap">
          <Brand />
          <div className="order-last w-full lg:order-none lg:w-auto lg:flex-1">
            <CompactSearch key={`${search.mode}/${search.query}`} search={search} reading={reading} />
          </div>
          <div className="ml-auto flex items-center gap-2 max-[24rem]:gap-1">
            <Tabs inside />
            <ThemeSwitch inside />
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 py-1 max-[24rem]:gap-1.5">
          <Brand />
          <Tabs />
          <div className="flex justify-end">
            <ThemeSwitch />
          </div>
        </div>
      )}
    </header>
  );
}

function Brand() {
  return (
    <Link to="/" className="pointer-events-auto flex w-fit shrink-0 items-center gap-2.5 rounded-lg" aria-label="Recto, home">
      <img src="/logo.svg" alt="" className="size-8" />
      <span className="title text-xl max-[26rem]:hidden">Recto</span>
    </Link>
  );
}

/** The pages, in a capsule; a pill slides to the one that is open. */
function Tabs({ inside = false }) {
  const here = current(useLocation().pathname);
  return (
    <nav
      aria-label="Main"
      className={`pointer-events-auto flex items-center rounded-full p-1 text-[14px] font-medium ${inside ? "bg-wash/70" : "glass"}`}
    >
      {LINKS.map(({ to, label }) => {
        const active = here === to;
        return (
          <Link
            key={to}
            to={to}
            aria-current={active ? "page" : undefined}
            className={`relative rounded-full px-3 py-1.5 transition-colors max-[24rem]:px-2 max-[24rem]:text-[13px] sm:px-4 ${active ? "text-paper" : "text-quiet hover:text-ink"}`}
          >
            {active && (
              <motion.span
                layoutId="tab"
                className="absolute inset-0 rounded-full bg-ink"
                transition={{ type: "spring", bounce: 0.2, duration: 0.55 }}
              />
            )}
            <span className="relative">{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

function ThemeSwitch({ inside = false }) {
  const { theme, toggleTheme } = useTheme();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={dark ? "Switch to the light theme" : "Switch to the dark theme"}
      className={`pointer-events-auto grid size-10 shrink-0 place-items-center max-[24rem]:size-9 overflow-hidden rounded-full transition-colors hover:text-ink ${inside ? "bg-wash/70" : "glass"}`}
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.span
          key={theme}
          initial={{ rotate: -90, opacity: 0, scale: 0.6 }}
          animate={{ rotate: 0, opacity: 1, scale: 1 }}
          exit={{ rotate: 90, opacity: 0, scale: 0.6 }}
          transition={{ duration: 0.25 }}
        >
          {dark ? <Sun aria-hidden className="size-4.5" /> : <Moon aria-hidden className="size-4.5" />}
        </motion.span>
      </AnimatePresence>
    </button>
  );
}

function CompactSearch({ search, reading }) {
  return <SearchBar box={useSearchBox(search)} reading={reading} />;
}
