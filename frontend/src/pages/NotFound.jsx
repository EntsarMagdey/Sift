import { Link } from "react-router-dom";
import { Button } from "../components/Button.jsx";
import { useStage } from "../stage/store.js";

export function NotFound({ title = "There is nothing at this address" }) {
  useStage({ view: "archive" });
  return (
    <main className="flex min-h-[calc(100dvh-var(--bar))] flex-col items-center justify-center px-4 pb-24 text-center sm:px-8">
      <title>{`${title} – Recto`}</title>
      <div className="pointer-events-auto max-w-3xl">
        <h1 className="display mb-7 text-4xl sm:text-6xl">{title}</h1>
        <Button as={Link} to="/">
          Search the collection
        </Button>
      </div>
    </main>
  );
}
