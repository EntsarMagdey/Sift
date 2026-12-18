import { useId } from "react";
import { motion } from "framer-motion";

const MODES = [
  { value: "normal", label: "Normal" },
  { value: "wildcard", label: "Wildcard" },
];

/** Normal or wildcard search, as one switch. */
export function SearchMode({ mode, onChange, className = "" }) {
  const name = useId();
  return (
    <fieldset className={`flex shrink-0 rounded-full bg-wash p-1 ${className}`}>
      <legend className="sr-only">Search type</legend>
      {MODES.map(({ value, label }) => (
        <label
          key={value}
          className={`relative cursor-pointer rounded-full px-3.5 py-1.5 text-[15px] font-medium transition-colors has-focus-visible:outline-2 has-focus-visible:outline-accent ${
            mode === value ? "text-ink" : "text-quiet hover:text-ink"
          }`}
        >
          <input
            type="radio"
            name={name}
            value={value}
            checked={mode === value}
            onChange={() => onChange(value)}
            className="sr-only"
          />
          {mode === value && (
            <motion.span
              layoutId={`${name}-active`}
              className="absolute inset-0 rounded-full bg-sheet shadow-sm"
              transition={{ type: "spring", bounce: 0.15, duration: 0.4 }}
            />
          )}
          <span className="relative">{label}</span>
        </label>
      ))}
    </fieldset>
  );
}
