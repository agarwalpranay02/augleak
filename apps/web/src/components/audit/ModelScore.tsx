"use client";
// Score a model's predictions on the audited test set, split by whether each test image has a copy in
// training. This is the paper's audit analysis (Section 8) and the decomposition of Proposition 2,
// applied to the user's own model. Predictions never leave the device.
import { useMemo, useState } from "react";
import type { InputImage } from "@/lib/engine/engine";
import { pct } from "@/lib/format";

interface Pred { file: string; pred: string }

function parseCSV(text: string): Pred[] {
  const lines = text.replace(/\r/g, "").split("\n").filter((l) => l.trim());
  if (!lines.length) return [];
  const split = (l: string) => {
    const out: string[] = []; let cur = "", q = false;
    for (const ch of l) { if (ch === '"') q = !q; else if ((ch === "," || ch === "\t" || ch === ";") && !q) { out.push(cur); cur = ""; } else cur += ch; }
    out.push(cur); return out.map((s) => s.trim());
  };
  const head = split(lines[0]).map((h) => h.toLowerCase());
  let fi = head.findIndex((h) => /file|image|path|name/.test(h)), pi = head.findIndex((h) => /pred|label|class|output/.test(h));
  const hasHeader = fi >= 0 && pi >= 0;
  if (!hasHeader) { fi = 0; pi = 1; }
  return lines.slice(hasHeader ? 1 : 0).map(split).filter((r) => r.length > Math.max(fi, pi)).map((r) => ({ file: r[fi], pred: r[pi] }));
}

const norm = (s: string) => s.replace(/\\/g, "/").replace(/^\.?\//, "").toLowerCase();
const base = (s: string) => norm(s).split("/").pop() ?? "";

export function ModelScore({ test, flaggedIdx }: { test: InputImage[]; flaggedIdx: Set<number> }) {
  const [preds, setPreds] = useState<Pred[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const res = useMemo(() => {
    if (!preds) return null;
    const byPath = new Map<string, string>(), byBase = new Map<string, string[]>();
    preds.forEach((p) => { byPath.set(norm(p.file), p.pred); const b = base(p.file); byBase.set(b, [...(byBase.get(b) ?? []), p.pred]); });
    let matched = 0, cF = 0, nF = 0, cC = 0, nC = 0;
    test.forEach((t, i) => {
      const full = norm(t.name), b = base(t.name);
      let p = byPath.get(full);
      if (p === undefined) for (const [k, v] of byPath) if (full.endsWith("/" + k) || k.endsWith("/" + full)) { p = v; break; }
      if (p === undefined && byBase.get(b)?.length === 1) p = byBase.get(b)![0];
      if (p === undefined) return;
      matched++;
      const ok = p.trim().toLowerCase() === t.label.toLowerCase();
      if (flaggedIdx.has(i)) { nF++; if (ok) cF++; } else { nC++; if (ok) cC++; }
    });
    const n = nF + nC;
    return { matched, n, nF, nC, all: n ? (cF + cC) / n : NaN, aL: nF ? cF / nF : NaN, aU: nC ? cC / nC : NaN, q: n ? nF / n : NaN };
  }, [preds, test, flaggedIdx]);

  async function onFile(f: File | undefined) {
    if (!f) return;
    setErr(null);
    try {
      const p = parseCSV(await f.text());
      if (!p.length) throw new Error("No rows found. Use two columns: the test image's file name and the predicted class.");
      setPreds(p);
    } catch (e) { setErr(e instanceof Error ? e.message : String(e)); setPreds(null); }
  }

  return (
    <section className="sheet mt-10 p-5 sm:p-6" aria-labelledby="model-h">
      <h3 id="model-h" className="head head-s">Score your model on copied and clean test images</h3>
      <p className="small mt-2 measure">
        Upload your model&apos;s predictions on this test set as a CSV with two columns, <span className="kbd">file</span> and <span className="kbd">prediction</span> (the class folder name). AugLeak splits the accuracy into the images that have a copy in training and the ones that don&apos;t. The file is read on this device only.
      </p>
      <label className="btn btn-line btn-sm mt-4 cursor-pointer">
        Choose predictions CSV
        <input type="file" accept=".csv,.tsv,.txt,text/csv" className="sr-only" onChange={(e) => onFile(e.target.files?.[0])} />
      </label>
      {err && <p className="mt-3 rounded-md bg-[var(--mark-soft)] px-3 py-2 text-[14.5px]">{err}</p>}
      {res && (
        <div className="mt-6">
          {res.n === 0 ? (
            <p className="rounded-md bg-[var(--mark-soft)] px-3 py-2 text-[14.5px]">None of the {preds!.length} rows matched a test image. Use the file names as they appear in your test folder.</p>
          ) : (
            <>
              <div className="grid gap-px overflow-hidden rounded-md border border-[var(--line)] bg-[var(--line)] sm:grid-cols-3">
                {[["Whole test set", res.all, `${res.n} images`, "var(--ink)"], ["Test images with a copy in training", res.aL, `${res.nF} images`, "var(--mark)"], ["Test images without one", res.aU, `${res.nC} images`, "var(--train)"]].map(([k, v, s, c]) => (
                  <div key={k as string} className="bg-[var(--sheet)] p-4">
                    <p className="small">{k as string}</p>
                    <p className="head mt-1 text-[44px] leading-none num" style={{ color: c as string }}>{Number.isNaN(v as number) ? "–" : pct(v as number, 1)}</p>
                    <p className="tiny mt-1">{s as string}</p>
                  </div>
                ))}
              </div>
              <p className="small mt-4 measure">
                {res.matched} of {test.length} test images matched. The whole-set accuracy is {pct(res.q, 0)} × {Number.isNaN(res.aL) ? "–" : pct(res.aL, 1)} + {pct(1 - res.q, 0)} × {Number.isNaN(res.aU) ? "–" : pct(res.aU, 1)}
                {" "}(Proposition 2 of the paper). {res.aL - res.aU > 0.05 ? "Your model does much better on copied images, so the whole-set number is optimistic." : res.aU - res.aL > 0.05 ? "Your model does worse on copied images, which happens when copies are heavily edited; the whole-set number may be pessimistic." : "Copied and clean images score about the same here."}
              </p>
              <p className="tiny mt-2 measure">
                Treat the clean-image accuracy as a diagnostic, not the true accuracy: removing flagged images leaves a smaller test set that can be unrepresentative. The reliable fix is to retrain on a split by detected groups (Find copy groups) and validate on independently collected images.
              </p>
            </>
          )}
        </div>
      )}
    </section>
  );
}
