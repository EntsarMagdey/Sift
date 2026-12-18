import { lazy, Suspense, useMemo, useState } from "react";
import { MotionConfig } from "framer-motion";
import { createBrowserRouter, Outlet, RouterProvider, ScrollRestoration, useLocation, useSearchParams } from "react-router-dom";
import { Navbar } from "./components/Navbar.jsx";
import { ServerGate } from "./components/ServerGate.jsx";
import { StatsProvider, useStats } from "./context/StatsContext.jsx";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import { About } from "./pages/About.jsx";
import { DocumentDetails } from "./pages/DocumentDetails.jsx";
import { Home } from "./pages/Home.jsx";
import { IndexExplorer } from "./pages/IndexExplorer.jsx";
import { NotFound } from "./pages/NotFound.jsx";
import { SearchResults } from "./pages/SearchResults.jsx";
import { useStill } from "./utils/motion.js";
import { readAddress } from "./utils/query.js";

// The 3D code is large, so the pages appear first and the stage follows.
const StageView = lazy(() => import("./stage/StageView.jsx"));

function Layout() {
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const { stats } = useStats();
  // The server's split of the search on screen, handed up by the page for the bar's search box.
  const [reading, setReading] = useState(null);
  const context = useMemo(() => ({ setReading }), []);

  const ready = stats?.state === "ready";
  const address = readAddress(params);
  const showsSearch = pathname.startsWith("/document/") || (pathname === "/search" && address.query);

  return (
    <>
      {ready && (
        <Suspense fallback={null}>
          <StageView />
        </Suspense>
      )}
      {/* Pages let the pointer through to the stage, except where they have something of their own. */}
      <div className="pointer-events-none relative">
        <SkipLink />
        <Navbar search={ready && showsSearch ? address : null} reading={reading} />
        <div id="content" tabIndex={-1} className="outline-none">
          <ServerGate>
            <Outlet context={context} />
          </ServerGate>
        </div>
        <ScrollRestoration />
      </div>
    </>
  );
}

/** The first stop of the Tab key, so the bar need not be walked through on every page. */
function SkipLink() {
  return (
    <a
      href="#content"
      onClick={(event) => {
        event.preventDefault();
        const content = document.getElementById("content");
        (content.querySelector("[data-skip-to]") ?? content).focus();
      }}
      className="no-print pointer-events-auto fixed top-3 left-3 z-40 rounded-full bg-ink px-5 py-3 font-medium text-paper not-focus:sr-only"
    >
      Skip to the content
    </a>
  );
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    errorElement: <NotFound title="Something broke on this page" />,
    children: [
      { path: "/", element: <Home /> },
      { path: "/search", element: <SearchResults /> },
      { path: "/document/:docId", element: <DocumentDetails /> },
      { path: "/index", element: <IndexExplorer /> },
      { path: "/about", element: <About /> },
      { path: "*", element: <NotFound /> },
    ],
  },
]);

export function App() {
  const still = useStill();
  return (
    <ThemeProvider>
      <StatsProvider>
        <MotionConfig reducedMotion={still ? "always" : "never"}>
          <RouterProvider router={router} />
        </MotionConfig>
      </StatsProvider>
    </ThemeProvider>
  );
}
