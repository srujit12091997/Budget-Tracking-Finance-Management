import { useEffect, useRef, useState } from "react";

// Animates a number from its previous value to `target` using an ease-out curve.
// Respects the user's reduced-motion preference.
export function useCountUp(target, duration = 700) {
  const [value, setValue] = useState(Number(target) || 0);
  const fromRef = useRef(Number(target) || 0);
  const frameRef = useRef(0);

  useEffect(() => {
    const to = Number(target) || 0;
    const from = fromRef.current;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReduced || from === to) {
      fromRef.current = to;
      setValue(to);
      return undefined;
    }

    const start = performance.now();
    cancelAnimationFrame(frameRef.current);

    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(from + (to - from) * eased);
      if (progress < 1) {
        frameRef.current = requestAnimationFrame(tick);
      } else {
        fromRef.current = to;
      }
    };

    frameRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameRef.current);
  }, [target, duration]);

  return value;
}
