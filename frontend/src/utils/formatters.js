const whole = new Intl.NumberFormat("en-US");
const decimal = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const formatNumber = (value) => whole.format(value);
export const formatScore = (value) => decimal.format(value);

export const plural = (count, one, many = `${one}s`) => `${formatNumber(count)} ${count === 1 ? one : many}`;

/** The API measures in seconds. */
export function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return "–";
  const milliseconds = seconds * 1000;
  if (milliseconds < 1) return "< 1 ms";
  return milliseconds < 1000 ? `${Math.round(milliseconds)} ms` : `${seconds.toFixed(1)} s`;
}

export function readableUrl(url) {
  const bare = url.replace(/^https?:\/\//, "");
  try {
    return decodeURI(bare);
  } catch {
    return bare;
  }
}

/** Links come from the dataset, so only web addresses are allowed to become one. */
export const safeUrl = (url) => (/^https?:\/\//i.test(url ?? "") ? url : undefined);
