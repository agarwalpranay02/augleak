"use client";

import { useState } from "react";
import { cameras } from "@/data/cameras";

function points(value: number) {
  return (value > 0 ? "+" : "") + value.toFixed(2).replace("-", "−");
}

export function CameraStudy() {
  const [active, setActive] = useState(0);
  const row = cameras[active];
  return (
    <section id="cameras" aria-labelledby="camera-title" className="scroll-mt-20 border-t border-[var(--line)] py-14">
      <div className="wrap grid items-start gap-9 lg:grid-cols-2 lg:gap-16">
        <div>
          <p className="mono font-semibold uppercase tracking-widest text-[var(--train)]">Camera traps · 324 fine-tuning runs</p>
          <h2 id="camera-title" className="head head-l mt-4">Does a better score mean a better choice?</h2>
          <p className="lede mt-5">A camera captures several frames in one burst. Train on the first and a model can recognise the scene when you show it the last.</p>
          <p className="mt-4">We chose a model twice, using separate bursts or bursts also seen during training. We then tested both choices on the same new events. A positive cost means the second choice was worse.</p>
          <div className="small mt-6 flex flex-wrap gap-4">
            <a href="/camera-decisions.csv" download className="underline underline-offset-4">Download Serengeti decisions</a>
            <a href="https://github.com/agarwalpranay02/augleak/tree/main/research/balanced" className="underline underline-offset-4">Protocol and code</a>
          </div>
        </div>
        <div className="min-w-0 rounded-2xl border border-[var(--line)] bg-[var(--sheet)] p-5 sm:p-7">
          <div role="group" aria-label="Camera study" className="flex flex-wrap gap-2">
            {cameras.map((study,i) => <button type="button" key={study.name} onClick={() => setActive(i)} aria-pressed={active===i}
              className={"cursor-pointer rounded-full border px-4 py-2 text-sm font-semibold " + (active===i ? "border-[var(--train)] text-[var(--train)]" : "border-[var(--line)]")}>{study.name}</button>)}
          </div>
          <div aria-live="polite" aria-atomic="true">
            <p className="mt-5">{row.setup}</p>
            <dl className="mt-5 divide-y divide-[var(--line)] border-y border-[var(--line)]">
              {([["Best validation score change",row.lift],["Test cost of selection",row.cost]] as const).map(([label,value]) =>
                <div key={label} className="flex flex-wrap items-center justify-between gap-2 py-4">
                  <dt>{label}</dt><dd className="mono text-xl font-semibold">{points(value)} pp</dd>
                </div>)}
            </dl>
            <p className="small mt-4">{row.detail}</p>
            <p className="small mt-3">Values are percentage points. Each study uses its own labels, model choices and test split.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
