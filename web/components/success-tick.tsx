import type { CSSProperties } from "react";
import styles from "./success-tick.module.css";

const COLOURS = ["#1f8a4c", "#1d3fd6", "#fbf4e6", "#a98a5b", "#86a0ea"];

/**
 * Scraps of paper thrown up from the tick, mostly to the right because it sits at the left edge.
 * The numbers are fixed, so every render agrees.
 */
const SCRAPS = Array.from({ length: 44 }, (_, index) => {
  const spread = ((index * 37) % 44) / 43; // 0 to 1, in a mixed order
  const reach = 0.2 + ((index * index * 7 + index * 3) % 29) / 35;
  return {
    "--x": `${Math.round((spread * 1.15 - 0.15) * (200 + 150 * reach))}px`,
    "--up": `${Math.round(-50 - Math.sin(Math.PI * (0.2 + spread * 0.7)) * 260 * reach)}px`,
    "--turn": `${(index % 2 ? 1 : -1) * (260 + ((index * 53) % 300))}deg`,
    "--wait": `${220 + ((index * 29) % 90)}ms`,
    "--colour": COLOURS[index % COLOURS.length],
    "--shape": index % 3 ? "2px" : "50%",
  } as CSSProperties;
});

/** The tick draws itself, then the confetti goes off with the end of the stroke. */
export function SuccessTick() {
  return (
    <span className={styles.success} aria-hidden="true">
      <svg viewBox="0 0 48 48">
        <circle cx="24" cy="24" r="24" fill="#1f8a4c" />
        <path d="M13.5 25 21 32.5 35 17" pathLength={1} />
      </svg>
      {SCRAPS.map((style, index) => (
        <i key={index} style={style} />
      ))}
    </span>
  );
}
