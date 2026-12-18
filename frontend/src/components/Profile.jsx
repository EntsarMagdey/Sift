import { useEffect, useRef } from "react";
import { useTheme } from "../context/ThemeContext.jsx";
import { inkOf } from "../utils/inks.js";

/** Must match STRIP_BINS in backend/app/services/text_service.py. */
export const PROFILE_BINS = 480;

const BAR = 3;
const PITCH = 6;

/**
 * An article as a waveform, from its first word to its last: the more often the query words occur
 * at a place, the longer the bar, split into their colours. Dots are places without any of them.
 * `lines` are { group, at, count }; `at` is 0 at the start of the article and 1 at its end.
 */
export function Profile({ lines, groups, className = "" }) {
  const canvas = useRef(null);
  const { theme } = useTheme();

  useEffect(() => {
    const element = canvas.current;

    function draw() {
      const context = element.getContext("2d");
      const ratio = window.devicePixelRatio || 1;
      const width = element.clientWidth;
      const height = element.clientHeight;
      if (!context || !width || !height) return;
      element.width = Math.round(width * ratio);
      element.height = Math.round(height * ratio);
      context.scale(ratio, ratio);

      const size = Math.max(1, Math.floor((width + PITCH - BAR) / PITCH));
      const bars = Array.from({ length: size }, () => new Float32Array(groups));
      for (const { group, at, count } of lines) bars[Math.min(size - 1, Math.floor(at * size))][group] += count;
      const totals = bars.map((bar) => bar.reduce((sum, count) => sum + count, 0));
      const highest = Math.sqrt(Math.max(1, ...totals));
      const colours = Array.from({ length: groups }, (_, group) => inkOf(group));
      const dot = getComputedStyle(element).getPropertyValue("--rule");

      bars.forEach((bar, index) => {
        const x = index * PITCH;
        const total = totals[index];
        const length = total ? Math.max(BAR * 2, (Math.sqrt(total) / highest) * (height - 2)) : BAR;
        let y = (height - length) / 2;
        context.save();
        context.beginPath();
        context.roundRect(x, y, BAR, length, BAR / 2);
        if (total) {
          context.clip();
          bar.forEach((count, group) => {
            const part = (count / total) * length;
            context.fillStyle = colours[group];
            context.fillRect(x, y, BAR, part + 0.5);
            y += part;
          });
        } else {
          context.fillStyle = dot;
          context.fill();
        }
        context.restore();
      });
    }

    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(element);
    return () => observer.disconnect();
  }, [lines, groups, theme]);

  return <canvas ref={canvas} className={`block ${className}`} aria-hidden />;
}
