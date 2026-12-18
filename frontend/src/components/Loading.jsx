const SHEETS = Array.from({ length: 9 }, (_, index) => index);

/** A row of sheets that turn over one after the other while the engine works. */
export function Turning() {
  return (
    <div className="flex h-24 items-center gap-2 perspective-midrange" aria-hidden>
      {SHEETS.map((index) => (
        <span key={index} className="h-20 w-14 animate-turn rounded-sm bg-ink not-first:-ml-9" style={{ animationDelay: `${index * 130 - 2400}ms` }} />
      ))}
    </div>
  );
}

/** Placeholder for the results. It waits a moment, so fast searches never flash it. */
export function Loading({ label = "Searching" }) {
  return (
    <div role="status" aria-label={label} className="animate-settle [animation-delay:200ms]">
      <Turning />
      {[68, 44, 57].map((width) => (
        <div key={width} className="border-t border-rule py-8">
          <div className="h-7 rounded-full bg-wash" style={{ width: `${width}%` }} />
          <div className="mt-5 h-4 rounded-full bg-wash" />
          <div className="mt-3 h-4 rounded-full bg-wash" style={{ width: `${width + 20}%` }} />
        </div>
      ))}
    </div>
  );
}
