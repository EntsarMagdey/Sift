import { useState } from "react";
import { Button } from "./Button.jsx";
import { Turning } from "./Loading.jsx";
import { useStats } from "../context/StatsContext.jsx";

/** Holds the pages back until the server has the collection in memory. */
export function ServerGate({ children }) {
  const { stats, unreachable } = useStats();

  if (stats?.state === "ready") return children;

  if (unreachable) {
    return (
      <Notice title="The search server isn't answering">
        <p>Start it from the project folder. This page connects by itself once the server is up.</p>
        <Command>python -m uvicorn app.main:app --app-dir backend</Command>
      </Notice>
    );
  }

  if (stats?.state === "missing") {
    const documents = stats.missing.includes("documents");
    return (
      <Notice title={documents ? "The documents aren't on this computer yet" : "The index isn't built yet"}>
        <p>Run this in the project folder, then check again.</p>
        <Command>{documents ? "python scripts/download_assets.py" : "python build_index.py"}</Command>
        <ReloadButton>Check again</ReloadButton>
      </Notice>
    );
  }

  if (stats?.state === "error") {
    return (
      <Notice title="The collection couldn't be opened">
        <p>One of the data files is damaged or unreadable. The server window shows the exact reason. Rebuilding the index usually fixes it.</p>
        <Command>python build_index.py</Command>
        <ReloadButton>Try again</ReloadButton>
      </Notice>
    );
  }

  return (
    <Notice title="Opening the collection">
      <Turning />
      <p role="status">{stats?.step || "Connecting"}. This happens once, when the server starts.</p>
    </Notice>
  );
}

function ReloadButton({ children }) {
  const { reload } = useStats();
  const [waiting, setWaiting] = useState(false);
  return (
    <Button
      disabled={waiting}
      onClick={async () => {
        setWaiting(true);
        await reload();
        setWaiting(false);
      }}
    >
      {children}
    </Button>
  );
}

function Notice({ title, children }) {
  return (
    <main className="pointer-events-auto mx-auto flex min-h-[calc(100dvh-var(--bar))] max-w-2xl flex-col justify-center px-6 py-16">
      <title>{`${title} – Recto`}</title>
      <h1 className="display text-4xl sm:text-6xl">{title}</h1>
      <div className="mt-8 flex flex-col items-start gap-5 text-lg text-quiet [&>div]:w-full">{children}</div>
    </main>
  );
}

function Command({ children }) {
  return <code className="block max-w-full scroll-soft overflow-x-auto rounded-2xl bg-wash px-5 py-3 text-[15px] whitespace-nowrap text-ink">{children}</code>;
}
