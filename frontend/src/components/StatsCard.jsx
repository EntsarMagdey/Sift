/** One figure about the system. */
export function StatsCard({ value, label, note, small }) {
  return (
    <div>
      <dd className={`tabular-nums ${small ? "title text-base sm:text-2xl" : "display text-[clamp(1.6rem,7.4vw,2.25rem)] sm:text-5xl"}`}>{value}</dd>
      <dt className={`text-quiet ${small ? "text-[13px] leading-tight sm:text-sm" : "mt-3 text-base"}`}>{label}</dt>
      {note && <dd className="text-sm text-quiet">{note}</dd>}
    </div>
  );
}
