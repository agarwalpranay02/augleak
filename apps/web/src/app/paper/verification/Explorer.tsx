"use client";

import { useState } from "react";
import trees from "@/lib/audit-trees.json";

type Step = [next: number, candidates: string, required: number, compatible: number];
const choices = ["Promotion removes a saving", "Promotion creates a saving"];
const tab = "rounded-md border border-[var(--line)] px-3 py-2 text-sm font-semibold aria-pressed:border-[var(--train)] aria-pressed:bg-[var(--train-soft)] aria-pressed:text-[var(--train)]";

export default function Explorer() {
  const [example, setExample] = useState(0);
  const [priority, setPriority] = useState(0);
  const [answers, setAnswers] = useState("");
  const game = trees[example];
  const variant = game.variants[priority];
  const steps = variant.steps as unknown as Record<string, Step>;
  const [ask, labels, need, count] = steps[answers];
  const log = Array.from(answers, (v, i) => ({ row: steps[answers.slice(0, i)][0], value: v }));
  return (
    <section className="my-9" aria-label="Interactive audit">
      <div className="flex flex-wrap gap-2">
        {choices.map((name, i) => <button className={tab} key={name} aria-pressed={example === i}
          onClick={() => { setExample(i); setAnswers(""); }}>{name}</button>)}
      </div>
      <div className="my-5 grid gap-4 md:grid-cols-2">
        {game.variants.map(({ order, batch, tree }, i) => (
          <button key={order} aria-pressed={priority === i} onClick={() => { setPriority(i); setAnswers(""); }}
            className="rounded-lg border border-[var(--line)] bg-[var(--sheet)] p-5 text-left aria-pressed:border-[var(--train)] aria-pressed:ring-1 aria-pressed:ring-[var(--train)]">
            <span className="flex flex-wrap justify-between gap-2 font-semibold">
              <span>{i ? "Pooled winner first" : "Original order"}</span>
              <span className="font-mono text-[var(--train)]">{order.split("").join(" → ")}</span>
            </span>
            {[batch, tree].map((cost, j) => <span key={j} className="mt-4 grid grid-cols-[5rem_1fr_1rem] items-center gap-3 text-sm">
              <span>{j ? "Adaptive" : "Batch"}</span>
              <span className="grid grid-cols-8 gap-1" aria-hidden="true">
                {game.rows.map((_, k) => <span key={k} className={"h-4 rounded-sm " + (k >= cost ? "border border-dashed border-[var(--ink-3)]" : j ? "bg-[var(--train)]" : "bg-[var(--ink-3)]")} />)}
              </span>
              <b>{cost}</b>
            </span>)}
          </button>
        ))}
      </div>
      <p className="small">Minimum worst-case checks with at most one wrong reply. Each order must settle the same {game.common} cases. Select an order to try its optimal tree.</p>
      <div className="mt-6 grid overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--sheet)] md:grid-cols-2">
        <div className="p-4 sm:p-6">
          <div className="grid grid-cols-[2fr_1fr_1fr_1fr_2fr] py-2 text-center text-xs font-semibold uppercase tracking-wider text-[var(--ink-2)]">
            <span>Key</span><span>A</span><span>B</span><span>C</span><span>Reply</span>
          </div>
          {game.rows.map((bits, i) => {
            const answered = log.find(r => r.row === i + 1);
            return <div key={i} className={"grid grid-cols-[2fr_1fr_1fr_1fr_2fr] items-center border-t border-[var(--line-2)] py-2 text-center font-mono text-sm " + (ask === i+1 ? "bg-[var(--train-soft)] font-bold text-[var(--train)]" : "")}>
              <span>{i + 1}</span>{bits.split("").map((b, j) => <span key={j}>{b}</span>)}
              <span>{answered ? (answered.value === "1" ? "In" : "Out") : ask === i+1 ? "Next" : "·"}</span>
            </div>;
          })}
        </div>
        <div className="flex flex-col justify-between gap-5 bg-[var(--table)] p-6 sm:p-8">
          <div aria-live="polite" aria-atomic="true">
            <p className="font-mono text-xs uppercase tracking-wider">{answers.length} checks used · {variant.tree} maximum</p>
            <h3 className="head head-m mt-5">{ask ? "Is source "+ask+" eligible?" : labels.length===1 ? "Verified model "+labels : "Abstain"}</h3>
            <p className="mt-3">{ask ? "Report whether this source was absent from training. One reply may be wrong." : labels.length===1 ? "The same model wins for every source assignment consistent with these replies." : "No mandatory case remains. The replies leave more than one possible winner."}</p>
            <p className="small mt-5">Possible winners: {labels.split("").join(", ")}<br />Compatible assignments: {count}<br />Mandatory cases left: {need}</p>
          </div>
          <div>
            {ask>0 && <div className="flex flex-wrap gap-2">
              <button className="btn btn-primary" onClick={() => setAnswers(answers+"1")}>Eligible · In</button>
              <button className="btn btn-line" onClick={() => setAnswers(answers+"0")}>Exposed · Out</button>
            </div>}
            <div className="mt-5 flex gap-5 text-sm">
              <button className="underline disabled:opacity-40" disabled={!answers} onClick={() => setAnswers(answers.slice(0,-1))}>Undo</button>
              <button className="underline disabled:opacity-40" disabled={!answers} onClick={() => setAnswers("")}>Restart</button>
            </div>
          </div>
        </div>
      </div>
      <p className="small mt-3">A 1 marks a correct prediction. Each eligible row contributes its hits. An additional neutral source keeps the validation set nonempty without changing the scores. Changing the example or order starts a new audit.</p>
    </section>
  );
}
