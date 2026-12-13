"use client";

import { useState } from "react";
import results from "@/data/selection.json";

const methods = ["No filtering", "Pixel matching", "Random · pixel count", "SSCD matching", "Random · SSCD count", "Known source IDs"];
const datasets = ["CIFAR-10", "EuroSAT", "Ridge gourd", "Brinjal"] as const;
const levels = ["0", "50", "100"] as const;

export function Selection() {
  const [dataset, setDataset] = useState<(typeof datasets)[number]>("CIFAR-10");
  const [level, setLevel] = useState<(typeof levels)[number]>("100");
  const losses = results[dataset][level];
  const scale = Math.max(1, Math.ceil(Math.max(...losses)));
  return (
    <section id="selection" aria-labelledby="selection-heading" className="wrap grid scroll-mt-24 gap-9 border-t border-[var(--line)] py-14 lg:grid-cols-2 lg:gap-16">
      <div>
        <p className="tiny mb-3">Model selection · one nearest neighbour</p>
        <h2 className="head head-l" id="selection-heading">Can an audit recover the better choice?</h2>
        <p className="lede mt-5">Pick a classifier on a validation set, then score it on separate photographs. The bars show how many accuracy points that choice cost compared with the best classifier on those photographs.</p>
        <p className="small mt-4">We filtered the training gallery for validation only. Each random control removes the same number of images from each class as the corresponding detector. All methods use the same unfiltered gallery at test time.</p>
        <p className="small mt-4">{dataset === "EuroSAT"
          ? "Every strategy picked a test winner in all ten groups. Zero loss means the model choice held up. Accuracy still rose when copies were added."
          : dataset === "CIFAR-10"
          ? "At full exposure, SSCD filtering found the best classifier in all ten groups even though it missed 356 of 1,500 copies."
          : dataset === "Ridge gourd"
          ? "At full exposure, pixel filtering increased average loss from 0.58 to 1.42 points."
          : "At full exposure, pixel filtering reduced average loss from 0.82 points to zero."}</p>
      </div>
      <div>
        <div className="flex flex-wrap gap-4">
          <label className="small flex grow flex-col gap-2">Dataset
            <select className="rounded-md border border-[var(--line)] bg-transparent p-2 text-base" value={dataset} onChange={e => setDataset(e.target.value as typeof dataset)}>
              {datasets.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </label>
          <label className="small flex grow flex-col gap-2">Validation images with copies
            <select className="rounded-md border border-[var(--line)] bg-transparent p-2 text-base" value={level} onChange={e => setLevel(e.target.value as typeof level)}>
              {levels.map(x => <option key={x} value={x}>{x}%</option>)}
            </select>
          </label>
        </div>
        <p className="small mt-6">Mean loss in percentage points · lower is better</p>
        <div aria-live="polite" aria-atomic="true">
          <span className="sr-only">{dataset}, {level}% exposure</span>
          {losses.map((v,i) => <div key={methods[i]} className="mt-3 grid grid-cols-[minmax(0,10rem)_1fr_3rem] items-center gap-3 text-sm">
            <span>{methods[i]}</span>
            <div className="h-3 rounded-sm bg-[var(--line)]" aria-hidden="true">
              <div className="h-full rounded-sm" style={{width: 100*v/scale+"%", background:i===1 || i===3 ? "var(--train)" : "var(--ink-2)"}} />
            </div>
            <span className="num text-right">{v.toFixed(2)}</span>
          </div>)}
        </div>
        <p className="small mt-5">Scale 0–{scale} points. Nominal threshold 0.001. {(dataset === "CIFAR-10" || dataset === "EuroSAT") ? "Ten disjoint panels, each with 150 validation and 150 test images. Candidates were SSCD, DINOv2 and CLIP." : "Ten repeated splits of the same sources. Candidates were SSCD and DINOv2. Only processed variants were used."}</p>
      </div>
    </section>
  );
}
