"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { NAV, SITE } from "@/lib/site";
import { Wordmark } from "./Logo";
import { ThemeToggle } from "./Theme";

const active = (path: string, href: string) => path === href || path.startsWith(href + "/") || (href === "/paper" && path.startsWith("/datasets"));

export function Header() {
  const path = usePathname() ?? "/";
  const [open, setOpen] = useState(false);
  const [menuPath, setMenuPath] = useState(path);
  if (menuPath !== path) { setMenuPath(path); setOpen(false); }
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className="sticky top-0 z-50 border-b border-[var(--line)] bg-[var(--table)]/88 backdrop-blur-md no-print" style={{ paddingTop: "env(safe-area-inset-top)" }}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded focus:bg-[var(--sheet)] focus:px-3 focus:py-2">Skip to content</a>
      <div className="wrap flex h-[60px] items-center gap-5">
        <Link href="/" aria-label="AugLeak home" className="shrink-0"><Wordmark /></Link>
        <nav aria-label="Main" className="hidden items-center gap-0.5 lg:flex">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(path, n.href) ? "page" : undefined}
              className={`relative rounded px-3 py-2 text-[15.5px] font-medium transition-colors ${active(path, n.href) ? "text-[var(--ink)]" : "text-[var(--ink-2)] hover:text-[var(--ink)]"}`}>
              {n.label}
              {active(path, n.href) && <span aria-hidden="true" className="absolute inset-x-3 -bottom-[13px] h-[2px] bg-[var(--mark)]" />}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-1.5">
          <ThemeToggle />
          <a href={SITE.github} target="_blank" rel="noreferrer" className="hidden h-10 w-10 items-center justify-center rounded text-[var(--ink-2)] hover:text-[var(--ink)] sm:inline-flex" aria-label="Source code on GitHub">
            <GitHubIcon />
          </a>
          <Link href="/account" className="btn btn-sm btn-line hidden md:inline-flex">Account</Link>
          <Link href="/audit" className="btn btn-sm btn-ink hidden sm:inline-flex">Audit a dataset</Link>
          <button type="button" className="inline-flex h-10 w-10 items-center justify-center rounded lg:hidden" aria-expanded={open} aria-controls="mobile-nav"
            aria-label={open ? "Close menu" : "Open menu"} onClick={() => setOpen((o) => !o)}>
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              {open ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label="Main" className="border-t border-[var(--line)] bg-[var(--table)] lg:hidden">
          <ul className="wrap grid gap-0.5 py-3">
            {[{ href: "/", label: "Home" }, ...NAV, { href: "/about", label: "About" }, { href: "/account", label: "Account and API keys" }].map((n) => (
              <li key={n.href}>
                <Link href={n.href} aria-current={path === n.href ? "page" : undefined}
                  className={`block rounded px-3 py-3 text-[17px] font-medium ${path === n.href ? "bg-[var(--sheet)]" : ""}`}>{n.label}</Link>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </header>
  );
}

/** Phone tab bar: the app's four places, thumb-reachable, as in a native app. */
export function TabBar() {
  const path = usePathname() ?? "/";
  const icons: Record<string, React.ReactNode> = {
    "/audit": <path d="M4 5h7v14H4zM13 5h7v14h-7M7.5 9c3-3 6-3 9 0" />,
    "/inspect": <path d="M10.5 17a6.5 6.5 0 1 1 0-13 6.5 6.5 0 0 1 0 13zM15.5 15.5 20 20" />,
    "/paper": <path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7" />,
    "/install": <path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19h14" />,
  };
  return (
    <nav aria-label="Tabs" className="fixed inset-x-0 bottom-0 z-50 border-t border-[var(--line)] bg-[var(--table)]/92 backdrop-blur-md sm:hidden no-print"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}>
      <ul className="grid grid-cols-4">
        {NAV.filter((n) => n.tab).map((n) => (
          <li key={n.href}>
            <Link href={n.href} aria-current={active(path, n.href) ? "page" : undefined}
              className={`flex flex-col items-center gap-0.5 py-2 text-[12px] font-semibold ${active(path, n.href) ? "text-[var(--mark)]" : "text-[var(--ink-2)]"}`}>
              <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{icons[n.href]}</svg>
              {n.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function GitHubIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={className} fill="currentColor" aria-hidden="true">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
    </svg>
  );
}

export function Footer() {
  return (
    <footer className="mt-24 border-t border-[var(--line)] pb-20 sm:pb-0 no-print">
      <div className="wrap grid gap-10 py-12 md:grid-cols-[1.5fr_1fr_1fr_1fr]">
        <div>
          <Wordmark />
          <p className="small mt-4 max-w-sm">Finds augmented copies that cross a train/test split, from the pixels alone. Audits run on your device; your images are never uploaded.</p>
        </div>
        <FooterCol title="Use it" links={[["/audit", "Check a split"], ["/audit?mode=groups", "Find copy groups"], ["/audit?mode=model", "Score a model on clean images"], ["/inspect", "Compare two images"], ["/install", "Install the app"]]} />
        <FooterCol title="The research" links={[["/paper", "Paper"], ["/paper/theory", "Theory"], ["/paper/results", "Results"], ["/paper/detector", "Detector"], ["/datasets", "Dataset audits"]]} />
        <FooterCol title="AugLeak" links={[["/docs", "Docs and API"], [SITE.github, "Source code"], ["/about", "About"], ["/legal/privacy", "Privacy"], ["/legal/terms", "Terms"]]} />
      </div>
      <div className="border-t border-[var(--line)]">
        <div className="wrap flex flex-col gap-1 py-5 tiny sm:flex-row sm:items-center sm:justify-between">
          <p>© 2026 <a className="underline" href={SITE.founderUrl} target="_blank" rel="noreferrer">{SITE.founder}</a></p>
          <p>Version {SITE.version}. The browser detector gives the same results as the paper&apos;s Python code.</p>
        </div>
      </div>
    </footer>
  );
}

function FooterCol({ title, links }: { title: string; links: [string, string][] }) {
  return (
    <div>
      <h2 className="text-[15px] font-semibold">{title}</h2>
      <ul className="mt-3 grid gap-2 text-[15px]">
        {links.map(([href, label]) => (
          <li key={href}>
            {href.startsWith("http")
              ? <a className="text-[var(--ink-2)] hover:text-[var(--ink)]" href={href} target="_blank" rel="noreferrer">{label}</a>
              : <Link className="text-[var(--ink-2)] hover:text-[var(--ink)]" href={href}>{label}</Link>}
          </li>
        ))}
      </ul>
    </div>
  );
}
