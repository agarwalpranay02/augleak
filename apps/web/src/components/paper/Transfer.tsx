"use client";
import { useState } from "react";
import data from "@/data/transfer.json";

const families = [
  { key: "frozen", name: "Frozen features", desc: "Ten classifiers use features from ResNet-18 and MobileNetV3-Small. We vary the number of neighbours or the ridge penalty." },
  { key: "patch", name: "Small models", desc: "Six checkpoints come from two small networks trained from scratch, a vision transformer and an MLP-Mixer. Each trains for 12 epochs." },
  { key: "pretrained", name: "Fine-tuned ViT", desc: "On Flowers and SVHN we fine-tuned all 12 blocks of DINOv2 ViT-S/14. Each fit used about 22 million trainable parameters. We selected among epochs 1, 3 and 6." }
] as const;

function signed(n: number) {
  return (n > 0 ? "+" : "") + n.toFixed(2);
}

export function Transfer() {
  const [active, setActive] = useState(0);
  const family = families[active];
  const rows = data.filter(r => r.family === family.key);
  const scale = (n: number) => (n + 8) / 26 * 100 + "%";
  return <section id="transfer" aria-labelledby="transfer-title" className="scroll-mt-24 border-t border-[var(--line)] py-12">
    <div className="wrap">
      <div className="grid gap-6 lg:grid-cols-2 lg:gap-14">
        <div>
          <p className="num text-sm font-semibold text-[var(--train)]">5 NEW DATASETS &nbsp; / &nbsp; 10 PANELS EACH</p>
          <h2 className="head head-m mt-3" id="transfer-title">Does a higher score lead to a worse choice?</h2>
          <p className="small measure mt-4 text-base">We picked a model twice, first using validation images from separate sources and then using images with training copies. Both choices faced the same untouched test set.</p>
        </div>
        <div>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Model comparison">
            {families.map((f,i) => <button type="button" key={f.key} aria-pressed={active===i} onClick={()=>setActive(i)}
              className="rounded-md border px-3 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-4"
              style={{background: i===active?"var(--train-soft)":"var(--sheet)",borderColor:i===active?"var(--train)":"var(--line)"}}>{f.name}</button>)}
          </div>
          <p className="small measure mt-4">{family.desc}</p>
        </div>
      </div>
      <div className="mt-7 border-l-4 border-[var(--train)] pl-5">
        <h3 className="head head-s">What if the networks themselves compete?</h3>
        <p className="small mt-2 max-w-4xl">In 36 additional fits, we compared ResNet-18, MobileNetV3-Small and DINOv2 after eight epochs. Choosing with validation copies cost 2.75 test points on Flowers and gained 0.26 on brinjal. Each figure averages three paired runs on the same archive. We introduced overlap deliberately and preserved the published brinjal test sources.</p>
        <a className="small mt-2 inline-block underline underline-offset-4" href="https://github.com/agarwalpranay02/augleak/tree/main/research/repeat">See every run and the training code</a>
      </div>
      <div className="sheet mt-7 p-5 sm:p-8" aria-live="polite" aria-atomic="true">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="head text-xl">Test accuracy lost to selection</h3>
          <span className="small">Percentage points &middot; 95% intervals</span>
        </div>
        <p className="small mt-2">Right of zero means the choice made with copies performed worse. The line shows the uncertainty around each estimate.</p>
        <div className="mt-6">
          {rows.map(row=><div key={row.dataset} className="grid items-center gap-3 border-t border-[var(--line)] py-4 md:grid-cols-[12rem_minmax(0,1fr)_12rem]">
            <div><p className="font-semibold">{row.dataset}</p><p className="num text-sm"><span className="sr-only">Clean choice </span>{row.clean}% &rarr; <span className="sr-only">Exposed choice </span>{row.exposed}%</p></div>
            <div className="relative h-7" aria-hidden="true">
              <div className="absolute top-1/2 h-px w-full bg-[var(--line)]"/>
              <div className="absolute top-0 h-full border-l border-dashed" style={{left:scale(0)}}/>
              <div className="absolute top-1/2 h-[3px] -translate-y-1/2 rounded-sm bg-[var(--train)]" style={{left:scale(row.low),width:(row.high-row.low)/26*100+"%"}}/>
              <div className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-[var(--train)] ring-2 ring-[var(--sheet)]" style={{left:scale(row.cost)}}/>
            </div>
            <div className="num text-sm md:text-right"><strong className="text-lg">{signed(row.cost)}</strong> [{signed(row.low)}, {signed(row.high)}]</div>
          </div>)}
        </div>
        <p className="small mt-2 border-t border-[var(--line)] pt-4">{family.key==="frozen" ? "Only Fashion-MNIST and MNIST showed clear losses after correcting for the five comparisons. Both adjusted p-values were 0.003." : family.key==="patch" ? "The small models often picked the same checkpoint. On MNIST the observed test difference was zero across all ten panels." : "On Flowers, validation accuracy rose by 9.40 points with copies, yet either choice averaged 85.40% on test. These runs reuse the original panels. Several training settings changed along with model size."}</p>
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <p className="small">Each panel swaps which block has training copies. We average the two directions before computing pointwise intervals. Differences use unrounded scores. <a className="underline underline-offset-4" href="/transfer-results.csv" download>Download all comparisons (CSV)</a></p>
        <p className="small">In a separate simulation across seven datasets, checking 6,527 of 24,600 source records recovered all 140 winning sets. Allowing one wrong answer per comparison, full inspection guaranteed the whole winner set in 58 cases and at least one specific winner in 107. <a className="underline underline-offset-4" href="https://github.com/agarwalpranay02/augleak/tree/main/research/transfer">Inspect the source checks</a></p>
      </div>
    </div>
  </section>;
}
