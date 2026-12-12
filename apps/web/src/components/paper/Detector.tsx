"use client";
import { useState } from "react";
import { heat, PRChart } from "@/components/charts/Charts";
import { DATA } from "@/data/paper";

const COLORS: Record<string, string> = {
  sem_sscd: "#995413", all_sscd: "#0c7567", sem_dinov2_s14: "#655dad", all_dinov2_s14: "#416d98",
  pix: "var(--mark)", all: "var(--test)", struct: "color-mix(in oklab, var(--mark) 55%, var(--sheet))", phash: "var(--ink-3)", phash_d4: "var(--ink-2)",
  sem: "#d08a1c", inv: "var(--train)", inv_clip_b32: "#2f7fd8", all_clip_b32: "#7aa7e6",
};
const ORDER = ["pix", "all", "struct", "phash_d4", "phash", "inv", "sem", "inv_clip_b32", "all_clip_b32", "sem_sscd", "all_sscd", "sem_dinov2_s14", "all_dinov2_s14"];
const DS = Object.keys(DATA.detect);
const ALPHA = ["0.01", "0.001", "0.0001"] as const;
const AL: Record<string, string> = { "0.01": "10⁻²", "0.001": "10⁻³", "0.0001": "10⁻⁴" };

export function Benchmark() {
  const [ds, setDs] = useState(DS[0]);
  const [hl, setHl] = useState<string>("pix");
  const ms = DATA.detect[ds];
  const keys = ORDER.filter((k) => ms[k]);
  const best = Math.max(...keys.map((k) => ms[k].ap));
  return (
    <div>
      <div className="seg" role="group" aria-label="Release">
        {DS.map((d) => <button key={d} type="button" aria-pressed={ds === d} onClick={() => setDs(d)}>{d}</button>)}
      </div>
      <div className="mt-7 grid gap-8 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
        <div className="scroll-x">
          <table className="tbl min-w-[520px]">
            <thead><tr><th>Method</th><th className="n">Average precision</th><th className="n">Images linked to a true copy</th><th className="n">False links</th></tr></thead>
            <tbody>
              {keys.map((k) => {
                const a = ms[k].at["0.001"];
                return (
                  <tr key={k} onMouseEnter={() => setHl(k)} onFocus={() => setHl(k)} tabIndex={0} className={hl === k ? "hl" : ""}>
                    <td><span className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle" style={{ background: COLORS[k] }} />{ms[k].name}</td>
                    <td className={`n ${ms[k].ap === best ? "font-bold" : ""}`}>{ms[k].ap.toFixed(2)}</td>
                    <td className="n">{a ? `${Math.round(100 * a.hit)}%` : "–"}</td>
                    <td className="n">{a ? `${(100 * a.false_link).toFixed(1)}%` : "–"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="tiny mt-2">Linked and false-link shares at α = 10⁻³: images joined to at least one true copy, and images joined to a same-class image of another photograph. On the leaf releases, reference identity is the source photograph. Some distinct photographs may show the same leaf. Hover or focus a row to highlight its curve.</p>
        </div>
        <PRChart title={`Precision and recall of copy pairs, ${ds}`} highlight={hl}
          curves={keys.map((k) => ({ id: k, label: ms[k].name, color: COLORS[k], pts: ms[k].curve, width: k === "pix" ? 2.6 : 1.6, dashed: k.endsWith("clip_b32") }))} />
      </div>
    </div>
  );
}

export function Calibration() {
  const rows = DS.map((d) => ({ d, a: DATA.detect[d].pix?.at }));
  return (
    <div className="scroll-x">
      <table className="tbl min-w-[520px]">
        <thead><tr><th>Release</th>{ALPHA.map((a) => <th key={a} className="n">α = {AL[a]}</th>)}</tr></thead>
        <tbody>
          {rows.filter((r) => r.a).map(({ d, a }) => (
            <tr key={d}><td>{d}</td>{ALPHA.map((al) => {
              const v = a![al]?.false_link;
              const over = v !== undefined && v > Number(al);
              return <td key={al} className={`n ${over ? "text-[var(--mark)]" : ""}`}>{v === undefined ? "–" : `${(100 * v).toFixed(v < 0.01 ? 2 : 1)}%`}</td>;
            })}</tr>
          ))}
        </tbody>
      </table>
      <p className="tiny mt-2">Share of images AugLeak (structure + hash) links to a same-class image of another photograph, against the nominal α. Red: above α. On ten-class CIFAR-Aug the rate stays at or below α; on the three-class leaf releases it is far higher, indicating that cross-class calibration can underestimate within-class false links.</p>
    </div>
  );
}

export function EditHeatmap() {
  const ms = DATA.detect["Leaf-B"];
  const keys = ["phash", "sem", "inv", "struct", "pix"].filter((k) => ms[k]?.variants);
  const edits = Object.keys(ms.pix.variants!).sort((a, b) => (ms.pix.variants![b] - ms.pix.variants![a]));
  const nice = (e: string) => e.replace(/_/g, " ").replace("BlackHat", "black-hat").replace("TopHat", "top-hat");
  return (
    <div className="scroll-x">
      <table className="min-w-[760px] border-separate" style={{ borderSpacing: 2 }}>
        <thead><tr><th className="w-44"><span className="sr-only">Method</span></th>{edits.map((e) => <th key={e} className="tiny h-24 align-bottom font-medium"><span className="inline-block -rotate-45 origin-bottom-left translate-x-3 whitespace-nowrap">{nice(e)}</span></th>)}</tr></thead>
        <tbody>
          {keys.map((k) => (
            <tr key={k}>
              <th className="pr-3 text-left text-[14px] font-medium">{ms[k].name}</th>
              {edits.map((e) => {
                const v = ms[k].variants![e] ?? 0;
                return <td key={e} className="h-10 w-10 text-center text-[12.5px] font-semibold num" style={{ background: heat(v), color: "var(--ink)" }}>{Math.round(100 * v)}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="tiny mt-2">Leaf-B: % of each edit&apos;s copies that end up in a detected group with a true copy, α = 10⁻³. ImageNet embeddings group filtered copies by filter, not by photograph; top-hat and black-hat copies defeat every method.</p>
    </div>
  );
}

export function Protocols() {
  const P = DATA.protocols;
  const cell = (v: number | undefined) => (v === undefined ? "–" : `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}`);
  return (
    <div className="scroll-x">
      <table className="tbl min-w-[720px]">
        <thead>
          <tr><th>Release</th><th>Views</th><th className="n">Random split</th><th className="n">Split by AugLeak groups</th><th className="n">Still exposed</th><th className="n">Random split, flagged images removed</th><th className="n">Test set kept</th></tr>
        </thead>
        <tbody>
          {P.map((r) => (
            <tr key={r.release + r.views}>
              <td>{r.release}</td><td>{r.views.includes("inv") ? "pixel + invariant" : "pixel"}</td>
              <td className="n text-[var(--mark)]">{cell(r.naive?.lp)}</td>
              <td className="n font-semibold">{cell(r.dgroup?.lp)}</td>
              <td className="n">{r.dgroup ? `${Math.round(100 * r.dgroup.exposed)}%` : "–"}</td>
              <td className="n">{cell(r.filter?.lp)}</td>
              <td className="n">{r.filter ? `${Math.round(100 * r.filter.kept)}%` : "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="tiny mt-2">Error of each protocol against the oracle split by true group, in points of linear-probe accuracy (mean of 3 seeds; the real-release gaps on the Results page average 5, so they differ slightly), α = 10⁻². Splitting by detected groups removes most of the inflation when the detector&apos;s views match the edits, even though most test images stay nominally exposed. Removing flagged test images is not a fix: what survives is small and unrepresentative.</p>
    </div>
  );
}
