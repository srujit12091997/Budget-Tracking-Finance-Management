import { createContext, useContext, useEffect, useMemo, useState } from "react";

const ThemeContext = createContext({ theme: "light", toggleTheme: () => {} });
const STORAGE_KEY = "finance-copilot-theme";

function getInitialTheme() {
  if (typeof window === "undefined") return "light";
  // Allow ?theme=dark|light to override (handy for shareable links and previews).
  const fromUrl = new URLSearchParams(window.location.search).get("theme");
  if (fromUrl === "light" || fromUrl === "dark") return fromUrl;
  const stored = window.localStorage.getItem(STORAGE_KEY);
  if (stored === "light" || stored === "dark") return stored;
  if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    return "dark";
  }
  return "light";
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      // ignore storage errors (private mode, etc.)
    }
  }, [theme]);

  const value = useMemo(
    () => ({
      theme,
      toggleTheme: () => setTheme((prev) => (prev === "dark" ? "light" : "dark")),
    }),
    [theme]
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}

const LIGHT_PALETTE = ["#0c4a6e", "#0369a1", "#0284c7", "#38bdf8", "#0f766e", "#14b8a6", "#22c55e", "#84cc16"];
const DARK_PALETTE = ["#60a5fa", "#38bdf8", "#22d3ee", "#2dd4bf", "#34d399", "#a3e635", "#fbbf24", "#f472b6"];

function chartsShouldAnimate() {
  if (typeof window === "undefined") return true;
  if (new URLSearchParams(window.location.search).has("static")) return false;
  return !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

// Shared, theme-aware colors for the chart components.
export function useChartTheme() {
  const { theme } = useTheme();
  const dark = theme === "dark";
  return {
    dark,
    animate: chartsShouldAnimate(),
    grid: dark ? "#26344b" : "#e2e8f0",
    axis: dark ? "#94a3b8" : "#64748b",
    palette: dark ? DARK_PALETTE : LIGHT_PALETTE,
    credit: dark ? "#38bdf8" : "#2563eb",
    debit: dark ? "#f87171" : "#dc2626",
  };
}
