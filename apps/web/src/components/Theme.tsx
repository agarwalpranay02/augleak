"use client";
import { useSyncExternalStore } from "react";

type Mode = "light" | "dark";
import { THEME_KEY as KEY } from "@/lib/theme";

function subscribe(cb: () => void) {
  window.addEventListener("augleak-theme", cb);
  return () => window.removeEventListener("augleak-theme", cb);
}

export function ThemeToggle() {
  const mode = useSyncExternalStore(subscribe, () => (document.documentElement.dataset.theme as Mode) || "light", () => null);
  function flip() {
    const next: Mode = mode === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", next === "dark" ? "#0e1113" : "#e5e9e6");
    try { localStorage.setItem(KEY, next); } catch { /* storage unavailable */ }
    window.dispatchEvent(new Event("augleak-theme"));
  }
  return (
    <button type="button" onClick={flip} className="inline-flex h-10 w-10 items-center justify-center rounded text-[var(--ink-2)] hover:text-[var(--ink)]"
      aria-label={mode === "dark" ? "Switch to light mode" : "Switch to dark mode"} title={mode === "dark" ? "Light mode" : "Dark mode"}>
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
        {mode === "dark"
          ? <><circle cx="12" cy="12" r="4.2" /><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" /></>
          : <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />}
      </svg>
    </button>
  );
}
