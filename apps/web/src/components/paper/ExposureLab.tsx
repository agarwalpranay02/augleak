"use client";
import { useState } from "react";
import samples from "@/data/exposure.json";

const pools = {
  "DINO-CLIP": ["DINOv2 + CLIP", "Ten nearest-neighbour and ridge classifiers on frozen features"],
  CNN: ["CNN checkpoints", "Six checkpoints from two convolutional training recipes"],
  "ResNet-Mobile": ["ResNet + MobileNet", "Ten nearest-neighbour and ridge classifiers on frozen features"],
};
const fmt = (v: number) => (Math.abs(v) < .005 ? "0.00" : v.toFixed(2).replace("-", "−"));
const x = (p: number) => 42 + 3.36 * p;
const y = (v: number) => 164 - v * 7.2;

export function ExposureLab() {
  const [pool, setPool] = useState<keyof typeof samples>("DINO-CLIP");
  const [index, setIndex] = useState(7);
  const rows = samples[pool];
  const [share, cost, low, high] = rows[index];
  return <section id="exposure" aria-labelledby="exposure-title" className="scroll-mt-20 border-t border-[var(--line)] py-14">
    <div className="wrap grid items-center gap-8 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16">
      <div>
        <p className="mono font-semibold uppercase tracking-widest text-[var(--train)]">CIFAR-10 · model selection</p>
        <h2 className="head head-l mt-4" id="exposure-title">Would you pick the same model?</h2>
        <p className="lede mt-5">Select a model on new photos, then choose again with edited training copies in validation. Test both choices on the same held-out images.</p>
        <fieldset className="mt-6">
          <legend className="mb-2 text-sm font-semibold">Compare candidates</legend>
          <div className="flex flex-wrap gap-2">{(Object.keys(samples) as (keyof typeof samples)[]).map(k =>
            <button type="button" key={k} aria-pressed={pool===k} onClick={()=>setPool(k)}
              className="rounded-lg border px-3 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-4"
              style={{borderColor:pool===k?"var(--train)":"var(--line)",background:pool===k?"var(--train-soft)":"var(--sheet)"}}>{pools[k][0]}</button>)}</div>
          <p className="small mt-3">{pools[pool][1]}.</p>
        </fieldset>
        <a className="mt-5 inline-block text-sm font-semibold underline underline-offset-4" href="/exposure.csv" download>Download all 27 comparisons (CSV)</a>
      </div>
      <div className="sheet p-4 sm:p-7">
        <div className="flex items-baseline justify-between gap-3">
          <label className="text-sm font-semibold" htmlFor="share-index">Validation photos with a training copy</label>
          <span className="num text-xl font-bold">{share}%</span>
        </div>
        <input id="share-index" className="w-full cursor-pointer accent-[var(--train)] min-h-9" type="range" min={0} max={rows.length-1} step={1} value={index}
          aria-valuetext={share+" percent"} onChange={e=>setIndex(Number(e.currentTarget.value))}/>
        <div className="my-2 flex flex-wrap items-baseline gap-x-3" aria-live="polite" aria-atomic="true">
          <strong className="head num text-[36px] text-[var(--train)]">{fmt(cost)} pp</strong>
          <span className="small">test accuracy cost · {share===0?"clean reference":"95% interval ["+fmt(low)+", "+fmt(high)+"]"}</span>
        </div>
        <svg viewBox="0 0 400 228" className="block w-full" role="img" aria-label={"Test accuracy cost in percentage points. "+rows.map(([s,v])=>s+"%: "+fmt(v)).join(", ")}>
          {[-4,0,5,10,15,20].map(v=><g key={v}>
            <path d={"M42 "+y(v)+"H380"} stroke={v===0?"var(--ink-2)":"var(--line)"}/>
            <text x="34" y={y(v)+4} fontSize="12" fill="currentColor" textAnchor="end">{v}</text>
          </g>)}
          {[0,20,40,60,80,100].map(p=><text key={p} x={x(p)} y="213" fontSize="12" textAnchor="middle" fill="currentColor">{p}%</text>)}
          <path d={"M"+x(share)+" 18V194"} stroke="var(--ink-3)" strokeDasharray="4 4"/>
          <polyline points={rows.map(([p,v])=>x(p)+","+y(v)).join(" ")} fill="none" stroke="var(--train)" strokeWidth="2.5"/>
          {rows.map(([p,v,l,h],i)=><g key={p} stroke="var(--train)" strokeWidth="1.5">
            <path d={"M"+x(p)+" "+y(l)+"V"+y(h)+"m-3 0h6M"+(x(p)-3)+" "+y(l)+"h6"}/>
            <circle cx={x(p)} cy={y(v)} r={i===index?6:3} fill={i===index?"var(--train)":"var(--sheet)"} />
          </g>)}
        </svg>
        <p className="tiny">Positive points mean a worse choice with copies. Bars show pointwise 95% intervals across ten panels. We vary validation images in 512 random orders per panel and keep the fitted models fixed.</p>
      </div>
    </div>
  </section>;
}
