import { Button } from "./Button.jsx";
import { describeError } from "../services/searchService.js";

export function ErrorMessage({ error, onRetry }) {
  return (
    <div role="alert" className="rounded-3xl bg-sheet p-6 sm:p-8">
      <h1 className="display text-3xl sm:text-4xl">This didn't load</h1>
      <p className="my-5 text-lg text-quiet">{describeError(error)}</p>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  );
}
