const INKS = 6;

/** The colour of a query word, as a CSS variable that follows the theme. Words after the sixth share a neutral one. */
const inkName = (group) => (group < INKS ? `--ink-${group}` : "--ink-rest");
export const inkStyle = (group) => ({ "--hl": `var(${inkName(group).replace("ink", "mark")})`, "--hl-text": `var(${inkName(group)})` });

/** The same colour for drawing on a canvas, which can't read CSS variables. */
const read = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
export const inkOf = (group) => read(inkName(group));
export const markOf = (group) => read(inkName(group).replace("ink", "mark"));
