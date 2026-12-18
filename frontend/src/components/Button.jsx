const VARIANTS = {
  solid: "bg-accent text-on-accent hover:opacity-85 active:scale-[0.98]",
  quiet: "bg-wash text-ink hover:bg-rule",
  plain: "text-ink hover:bg-wash",
};

const SIZES = {
  default: "h-11 rounded-full px-5 text-[15px]",
  large: "h-14 rounded-full px-7 text-base",
  icon: "size-10 rounded-full",
};

/** `as` lets a router link look like a button. */
export function Button({ as: Tag = "button", variant = "solid", size = "default", className = "", ...props }) {
  return (
    <Tag
      {...(Tag === "button" ? { type: "button" } : {})}
      className={`inline-flex shrink-0 items-center justify-center gap-2 font-medium whitespace-nowrap transition disabled:pointer-events-none disabled:opacity-35 [&_svg]:size-4.5 [&_svg]:shrink-0 ${VARIANTS[variant]} ${SIZES[size]} ${className}`}
      {...props}
    />
  );
}
