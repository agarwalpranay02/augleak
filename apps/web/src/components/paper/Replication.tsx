"use client";

import { useState } from "react";
import results from "@/data/replication.json";

const levels = [0, 20, 40, 60, 80, 100];

export function Replication() {
  const [level, setLevel] = useState(5);
  const [vote, setVote] = useState<"one" | "five">("one");
  const series = results[vote];
  const gap = series.SSCD[level] - series.DINOv2[level];
  return (
    <section id="replication" className="wrap grid scroll-mt-24 gap-9 border-t border-[var(--line)] py-14 lg:grid-cols-2 lg:gap-16">
      <div>
        <p className="tiny mb-3">Replication · CIFAR-10 · medium edits</p>
        <h2 className="head head-l">When does the lead change?</h2>
        <p className="lede mt-5">We repeated the experiment on 3,000 new queries in ten separate groups. Each group had 300 queries and 1,500 training images.</p>
        <p className="small mt-4">Move the slider to change how many queries have an edited copy in training. Switch from one neighbour to five to see how voting changes the result.</p>
        <p className="small mt-4">We also trained linear classifiers on these features. DINOv2 led at both endpoints with all three regularisation strengths.</p>
      </div>
      <div className="sheet min-w-0 p-5 sm:p-8">
        <div className="seg" role="group" aria-label="Neighbour vote">
          <button type="button" aria-pressed={vote === "one"} onClick={() => setVote("one")}>1 neighbour</button>
          <button type="button" aria-pressed={vote === "five"} onClick={() => setVote("five")}>5 neighbours</button>
        </div>
        <label htmlFor="dose" className="mt-6 flex justify-between gap-3 text-sm">
          <span>Queries with a copy</span><strong className="num">{levels[level]}%</strong>
        </label>
        <input className="mt-2 h-6 w-full cursor-pointer accent-[var(--mark)]" type="range" id="dose"
          value={levels[level]} min={0} max={100} step={20} onChange={(e) => setLevel(Number(e.target.value) / 20)}
          aria-valuetext={levels[level] + "% of queries"} />
        <p className="small mt-4">Classification accuracy</p>
        {Object.entries(series).map(([name, values]) => (
          <div key={name} className="mt-3 grid grid-cols-[4.2rem_1fr_4.2rem] items-center gap-2 text-sm">
            <span>{name}</span>
            <div className="h-3 rounded-sm bg-[var(--line)]" aria-hidden="true">
              <div className="h-full rounded-sm" style={{width: values[level] + "%", background: name === "SSCD" ? "var(--mark)" : name === "DINOv2" ? "var(--train)" : "var(--ink-2)"}} />
            </div>
            <span className="num text-right">{values[level].toFixed(2)}%</span>
          </div>
        ))}
        <p className="mt-6 font-semibold" aria-live="polite">{gap > 0 ? "SSCD" : "DINOv2"} leads by {Math.abs(gap).toFixed(2)} points.</p>
        <p className="small mt-2">On 850 original brinjal photos, the two methods nearly tied with full exposure and one neighbour. SSCD scored 97.81% and DINOv2 scored 97.92%.</p>
      </div>
    </section>
  );
}
