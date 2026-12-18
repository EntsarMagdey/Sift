/** Article texts come from Wikipedia, whose licence asks for this credit. */
export function Credit({ className = "" }) {
  return (
    <p className={`text-sm text-quiet ${className}`}>
      Article texts from{" "}
      <a href="https://en.wikipedia.org/" target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-ink">
        Wikipedia
      </a>
      ,{" "}
      <a
        href="https://creativecommons.org/licenses/by-sa/4.0/"
        target="_blank"
        rel="noreferrer"
        className="underline underline-offset-2 hover:text-ink"
      >
        CC BY-SA 4.0
      </a>
    </p>
  );
}

export function Footer() {
  return (
    <footer className="no-print relative flex flex-wrap justify-between gap-x-8 gap-y-2 pointer-events-auto border-t border-rule bg-paper px-5 py-6 sm:px-10">
      <p className="text-sm text-quiet">Information Retrieval project</p>
      <Credit />
    </footer>
  );
}
