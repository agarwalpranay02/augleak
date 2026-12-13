"use client";

import { useState } from "react";
import cifar from "@/data/replication.json";
import external from "@/data/external.json";

const levels = [0, 20, 40, 60, 80, 100];
const colors = { SSCD: "var(--mark)", DINOv2: "var(--train)", CLIP: "var(--ink-2)" };
const names = ["SSCD", "DINOv2", "CLIP"] as const;
const datasets = { "CIFAR-10": cifar, EuroSAT: external };
const x = (i: number) => 35 + i * 72;
const y = (value: number) => 12 + (100 - value) * 1.55;

export function Replication() {
  const [dataset, setDataset] = useState<keyof typeof datasets>("CIFAR-10");
  const [level, setLevel] = useState(5);
  const [vote, setVote] = useState<"one" | "five">("one");
  const series = datasets[dataset][vote];
  const gap = series.SSCD[level] - series.DINOv2[level];
  const message = Math.abs(gap) < 0.005 ? "SSCD and DINOv2 tie." :
    (gap > 0 ? "SSCD" : "DINOv2") + " leads by " + Math.abs(gap).toFixed(2) + " points.";
  return (
    <section id="replication" aria-labelledby="comparison-title" className="wrap grid scroll-mt-24 items-start gap-9 border-t border-[var(--line)] py-14 lg:grid-cols-2 lg:gap-16">
      <div className="min-w-0">
        <p className="tiny mb-3">Controlled comparison · medium edits</p>
        <h2 id="comparison-title" className="head head-l">When does the lead change?</h2>
        <p className="lede mt-5">Keep the test images fixed. Replace training images with edited copies of test images from the same class. See which classifiers benefit from the swap.</p>
        <div className="mt-6 grid grid-cols-2 gap-2" role="group" aria-label="Image collection">
          {(["CIFAR-10", "EuroSAT"] as const).map(d => (
            <button type="button" key={d} aria-pressed={d === dataset} onClick={() => setDataset(d)}
              className="rounded-md border p-3 text-left focus-visible:outline-2 focus-visible:outline-offset-4"
              style={{ borderColor: dataset === d ? "var(--train)" : "var(--line)", background: d === dataset ? "var(--train-soft)" : "var(--sheet)" }}>
              <span className="font-semibold">{d}</span>
              <span className="small mt-1 block">{d === "CIFAR-10" ? "Object photos · 32 px" : "Satellite tiles · 64 px"}</span>
            </button>
          ))}
        </div>
        <p className="small mt-5">Each collection has ten disjoint groups of 300 queries and 1,500 training images. The edits, class counts and number of training images stay fixed.</p>
        <p className="small mt-4">{dataset === "CIFAR-10"
          ? "At full exposure, SSCD overtook DINOv2 in all ten groups with one neighbour. Switching to five neighbours kept DINOv2 ahead."
          : "On EuroSAT, SSCD led DINOv2 in every group at every measured exposure with both voting rules. Distinct tiles may still show nearby locations."}</p>
        <div className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-sm">
          <a href="/benchmark-results.csv" download className="underline underline-offset-4">Download measurements (CSV)</a>
          {dataset === "EuroSAT" && <a href="https://zenodo.org/records/7711810" className="underline underline-offset-4">EuroSAT source</a>}
        </div>
      </div>
      <div className="sheet min-w-0 p-4 sm:p-6">
        <div className="seg" role="group" aria-label="Neighbour vote">
          <button type="button" aria-pressed={vote === "one"} onClick={() => setVote("one")}>1 neighbour</button>
          <button type="button" aria-pressed={vote === "five"} onClick={() => setVote("five")}>5 neighbours</button>
        </div>
        <p className="small mt-5">Mean classification accuracy (%) · {dataset}</p>
        <svg className="mt-3 w-full" viewBox="0 0 414 195" aria-hidden="true">
          {[0,25,50,75,100].map(t => <g key={t}>
            <line x1="35" x2="395" y1={y(t)} y2={y(t)} stroke="var(--line)" />
            <text x="28" y={y(t)+4} fill="var(--ink-2)" fontSize="11" textAnchor="end">{t}</text>
          </g>)}
          {levels.map((t,i)=><text key={t} x={x(i)} y="188" fill={i===level?"var(--ink)":"var(--ink-2)"} fontSize="12" fontWeight={i===level?700:400} textAnchor="middle">{t}%</text>)}
          <line x1={x(level)} x2={x(level)} y1="10" y2="167" stroke="var(--ink-2)" strokeDasharray="3 4"/>
          {names.map((name,k) => <g key={name} stroke={colors[name]}>
            <polyline points={series[name].map((v,i)=>x(i)+","+y(v)).join(" ")} strokeWidth="2.5" strokeDasharray={k===0?"none":k===1?"7 3":"2 3"} fill="none" />
            {series[name].map((v,i)=><circle key={i} cx={x(i)} cy={y(v)} r={i===level ? 4.5 : 2.6} fill="var(--sheet)" strokeWidth={i===level?2.8:1.6}/>)}
          </g>)}
        </svg>
        <label htmlFor="dose" className="mt-3 flex justify-between gap-3 text-sm">
          <span>Queries with a copy</span><strong className="num">{levels[level]}%</strong>
        </label>
        <input className="mt-1 h-7 w-full cursor-pointer accent-[var(--mark)]" type="range" id="dose" value={levels[level]}
          min={0} max={100} step={20} onChange={e=>setLevel(Number(e.target.value)/20)} aria-valuetext={levels[level]+"% of queries"} />
        <div aria-live="polite" aria-atomic="true">
          <span className="sr-only">{dataset}, {levels[level]}% exposure, {vote} neighbour vote</span>
          <dl className="mt-3 grid grid-cols-3 gap-2 border-t border-[var(--line)] pt-3">
            {names.map((name,k)=><div key={name}>
              <dt className="flex items-center gap-1 text-xs"><span className="inline-block w-4 border-t-2" style={{borderColor:colors[name],borderTopStyle:k===0?"solid":k===1?"dashed":"dotted"}}/>{name}</dt>
              <dd className="num mt-1 text-sm font-semibold sm:text-lg">{series[name][level].toFixed(2)}%</dd>
            </div>)}
          </dl>
          <p className="mt-4 text-sm">SSCD vs DINOv2 · <strong>{message}</strong></p>
        </div>
      </div>
    </section>
  );
}
