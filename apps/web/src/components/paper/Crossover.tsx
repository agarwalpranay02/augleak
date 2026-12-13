"use client";

import { useState } from "react";
import results from "@/data/crossover.json";

const choices = ["CNN", "Frozen", "Combined"] as const;
const names = { CNN: "CNN checkpoints", Frozen: "DINOv2 + CLIP", Combined: "All candidates" };
const descriptions = {
  CNN: "Six checkpoints from a small CNN trained from scratch with two augmentation settings. We test epochs 5, 10 and 20.",
  Frozen: "Ten classifiers use fixed DINOv2 or CLIP features. Each encoder supports one or five neighbours and three ridge penalties.",
  Combined: "All sixteen choices compete together. The frozen classifiers win on both datasets, so adding the CNNs leaves the average test scores unchanged.",
};
const signed = (value: number) => (value > 0 ? "+" : "") + value.toFixed(2);
export function Crossover() {
  const [family, setFamily] = useState<(typeof choices)[number]>("Frozen");
  return (
    <section className="wrap scroll-mt-24 border-t border-[var(--line)] py-14" id="crossover" aria-labelledby="cross-title">
      <div className="grid gap-7 lg:grid-cols-2 lg:gap-16">
        <div>
          <p className="tiny mb-3">Model choice Â· 80 training runs</p>
          <h2 id="cross-title" className="head head-l">Would you pick the same classifier?</h2>
          <p className="lede mt-5">Choose a model using validation images with edited copies in training. Choose again using images from separate sources. Both choices face the same untouched test set.</p>
        </div>
        <div className="self-end">
          <div role="group" aria-label="Classifier family" className="flex flex-wrap gap-2">
            {choices.map(key => <button type="button" key={key} aria-pressed={family === key}
              onClick={() => setFamily(key)}
              className="rounded-md border px-3 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-4"
              style={{ background: family === key ? "var(--train-soft)" : "var(--sheet)", borderColor: family === key ? "var(--train)" : "var(--line)" }}>
              {names[key]}</button>)}
          </div>
          <p className="small mt-4">{descriptions[family]}</p>
        </div>
      </div>
      <div aria-live="polite" aria-atomic="true" className="mt-7 grid gap-5 md:grid-cols-2">
        {(["cifar", "euro"] as const).map(key => {
          const data = results[key][family];
          const [delta,lo,hi] = data.cost;
          return <article className="sheet min-w-0 p-5 sm:p-7" key={key}>
            <h3 className="head text-xl">{key === "cifar" ? "CIFAR-10" : "EuroSAT"}</h3>
            <p className="small mt-4">Test accuracy of the chosen classifier</p>
            <dl className="my-5 grid gap-4">
              {(["clean","exposed"] as const).map(type => <div key={type}>
                <div className="flex flex-wrap justify-between gap-2 text-sm"><dt>{type === "clean" ? "Chosen on separate sources" : "Chosen with copies"}</dt>
                  <dd className="num font-semibold">{data[type][0].toFixed(2)}%</dd></div>
                <div aria-hidden="true" className="mt-2 h-2 overflow-hidden rounded-sm bg-[var(--line)]">
                  <div className="h-full" style={{width: data[type][0]+"%",background:type==="clean"?"var(--train)":"var(--mark)"}}/>
                </div>
              </div>)}
            </dl>
            <p className="border-t border-[var(--line)] pt-4 text-sm">Test accuracy {delta>0?"fell":"rose"} by <strong className="num">{Math.abs(delta).toFixed(2)} points</strong> when choosing with copies.</p>
            <p className="small mt-2">Clean minus exposed Â· 95% interval {signed(lo)} to {signed(hi)} points.</p>
            <p className="small mt-2">The two choices had no winning classifier in common in {data.disjoint} of 20 comparisons.</p>
          </article>;
        })}
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <p className="small">Each dataset has ten groups. Within each group, we swap which validation set has copies, average the two differences and compute a paired t interval across groups. A positive difference means choosing with copies cost accuracy.</p>
        <p className="small">All models exclude the SSCD copy detector. The results depend on the candidate list and dataset. Intervals are pointwise. Differences use unrounded scores. <a className="underline underline-offset-4" href="/validation-comparison.csv" download>Download aggregate scores (CSV)</a></p>
      </div>
    </section>
  );
}
