"use client";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { alphaLabel, pct } from "@/lib/format";
import { clearHistory, loadHistory, type AuditSummary } from "@/lib/history";
import { CheckSplit } from "./CheckSplit";
import { FindCopies } from "./FindCopies";

export function AuditApp() {
  const params = useSearchParams();
  const router = useRouter();
  const raw = params.get("mode");
  const mode = raw === "groups" ? "groups" : raw === "model" ? "model" : "split";
  const autoDemo = params.get("demo") === "1";
  const [history, setHistory] = useState<AuditSummary[]>([]);
  const refresh = useCallback(() => { loadHistory().then(setHistory); }, []);
  useEffect(refresh, [refresh]);

  const tabs = [
    { id: "split", label: "Check a split", sub: "Train and test folders: which test images have a copy in training" },
    { id: "groups", label: "Find copy groups", sub: "One folder, before you split: group the copies and split by the detected groups" },
    { id: "model", label: "Score a model", sub: "Check a split, then upload predictions: accuracy on copied vs. clean test images" },
  ] as const;

  return (
    <>
      <div role="tablist" aria-label="Audit mode" className="grid gap-2 md:grid-cols-3">
        {tabs.map((t) => (
          <button key={t.id} role="tab" aria-selected={mode === t.id}
            onClick={() => router.replace(t.id === "split" ? "/audit" : `/audit?mode=${t.id}`, { scroll: false })}
            className={`rounded-md border px-4 py-3.5 text-left transition-colors ${mode === t.id ? "border-[var(--ink)] bg-[var(--sheet)] shadow-[inset_0_-3px_0_var(--mark)]" : "border-[var(--line)] bg-transparent hover:bg-[var(--sheet)]"}`}>
            <span className="block text-[17px] font-semibold">{t.label}</span>
            <span className="block text-[14px] leading-snug text-[var(--ink-2)]">{t.sub}</span>
          </button>
        ))}
      </div>
      <div role="tabpanel" className="mt-8">
        {mode === "groups" ? <FindCopies onHistory={refresh} /> : <CheckSplit autoDemo={autoDemo} onHistory={refresh} focusModel={mode === "model"} />}
        {mode === "model" && <p className="small mt-4 measure">Run the split check above (or the demo), then upload your model&apos;s predictions in the panel that appears under the results.</p>}
      </div>

      {history.length > 0 && (
        <section className="mt-16 no-print" aria-label="Recent audits">
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="text-[18px] font-semibold">Recent audits on this device</h2>
            <button className="text-[14px] text-[var(--ink-2)] underline" onClick={async () => { await clearHistory(); refresh(); }}>Clear</button>
          </div>
          <p className="mt-1 text-[14px] text-[var(--ink-3)]">Summaries only, stored in this browser. Images are never stored.</p>
          <div className="sheet mt-4 overflow-x-auto">
            <table className="tbl">
              <thead><tr><th>When</th><th>What</th><th>Result</th><th className="n">Images</th><th className="n">α</th><th className="n">Time</th></tr></thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="whitespace-nowrap">{new Date(h.at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })}</td>
                    <td>{h.name}<span className="ml-2 tag tag-plain">{h.mode === "split" ? "split" : "groups"}</span></td>
                    <td>{h.headline} <span className="text-[var(--ink-3)]">({pct(h.share, 1)})</span></td>
                    <td className="n">{h.images.toLocaleString()}</td>
                    <td className="n">{alphaLabel(h.alpha)}</td>
                    <td className="n">{h.seconds.toFixed(1)} s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
