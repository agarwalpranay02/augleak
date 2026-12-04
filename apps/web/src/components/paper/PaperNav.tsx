"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { PAPER_NAV } from "@/lib/site";

/** Sub-navigation through the paper's parts. */
export function PaperNav() {
  const path = usePathname() ?? "";
  return (
    <nav aria-label="Paper sections" className="scroll-x border-b border-[var(--line)] no-print">
      <ul className="wrap flex gap-1">
        {PAPER_NAV.map((n) => {
          const on = path === n.href;
          return (
            <li key={n.href} className="shrink-0">
              <Link href={n.href} aria-current={on ? "page" : undefined}
                className={`relative block px-3 py-3 text-[15px] font-medium ${on ? "text-[var(--ink)]" : "text-[var(--ink-2)] hover:text-[var(--ink)]"}`}>
                {n.label}
                {on && <span aria-hidden="true" className="absolute inset-x-3 bottom-0 h-[2px] bg-[var(--ink)]" />}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

export function PageTitle({ title, lede, children }: { title: string; lede?: string; children?: React.ReactNode }) {
  return (
    <div className="wrap pt-10 pb-8 sm:pt-14">
      <h1 className="head head-l max-w-[22ch]">{title}</h1>
      {lede && <p className="lede mt-4">{lede}</p>}
      {children}
    </div>
  );
}
