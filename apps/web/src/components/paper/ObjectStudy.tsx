"use client";

import { useState } from "react";
import data from "@/data/objects.json";

const fmt = (x: number) => x.toFixed(2).replace("-", "−");
const labels = ["Accuracy", "Pretrained only", "Cross-entropy"];

export function ObjectStudy() {
  const [index, select] = useState(0);
  const rows = data[index];
  const mean = (j: number) => rows.reduce((s, row) => s + row[j], 0) / rows.length;
  return (
    <section id="objects" aria-labelledby="objects-title" className="scroll-mt-20 border-t border-[var(--line)] py-14">
      <div className="wrap grid items-start gap-9 lg:grid-cols-2 lg:gap-16">
        <div>
          <p className="mono font-semibold uppercase tracking-widest text-[var(--train)]">ETH-80 · 75 ResNet-18 fits</p>
          <h2 className="head head-l mt-4" id="objects-title">New angle, same object</h2>
          <p className="lede mt-5">A camera can take 41 pictures of one object. What happens when some views are used for training and the others to pick a model?</p>
          <p className="mt-4">In our first 30 fits, shared objects raised validation accuracy by 13.22 points. The selected models lost just 0.55 points on unseen objects.</p>
          <p className="mt-4">We trained 45 more models on the same archive, adding a control where neither validation set shares objects with training. Compare the choices across five folds, each with 16 held-out objects.</p>
          <div className="small mt-6 flex flex-wrap gap-4">
            <a href="/object-folds.csv" download className="underline underline-offset-4">Download all folds</a>
            <a href="https://github.com/agarwalpranay02/augleak/tree/main/research/control" className="underline underline-offset-4">Training code</a>
          </div>
        </div>
        <div className="min-w-0 rounded-2xl border border-[var(--line)] bg-[var(--sheet)] p-4 sm:p-7">
          <fieldset>
            <legend className="mb-3 font-semibold">Selection rule at epoch 16</legend>
            <div className="flex flex-wrap gap-2">{labels.map((label, i) =>
              <button type="button" key={label} aria-pressed={i === index} onClick={() => select(i)}
                className="rounded-lg border px-3 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-4"
                style={{borderColor: i === index ? "var(--train)" : "var(--line)", background: i === index ? "var(--train-soft)" : "var(--sheet)"}}>{label}</button>)}</div>
          </fieldset>
          <div aria-live="polite" className="mt-6">
            <p className="head head-m tabular-nums">{fmt(mean(2))} points</p>
            <p className="small mt-1">Mean test cost. Positive means the choice made with shared objects scored lower.</p>
            <table className="mt-5 w-full text-right text-sm tabular-nums">
              <caption className="sr-only">Held-out accuracy by fold and selection method</caption>
              <thead><tr>{["Fold","Clean","Shared","Cost"].map(x => <th key={x} className="pb-2 first:text-left">{x}</th>)}</tr></thead>
              <tbody>{rows.map(([clean, shared, cost], i) =>
                <tr className="border-t border-[var(--line)]" key={i}>
                  <th className="py-2 text-left" scope="row">{i + 1}</th>
                  <td>{fmt(clean)}%</td><td>{fmt(shared)}%</td><td className="font-semibold">{fmt(cost)}</td>
                </tr>)}</tbody>
            </table>
            <p className="small mt-4">For comparison, two clean choices differed by {fmt(mean(3))} points on average in absolute terms. This measures sensitivity to the validation set, not a significance threshold.</p>
          </div>
          <p className="small mt-3">Pretrained only uses accuracy with two recipes. The other rules compare all three. Ties receive equal weight. Costs use unrounded scores.</p>
        </div>
      </div>
    </section>
  );
}
