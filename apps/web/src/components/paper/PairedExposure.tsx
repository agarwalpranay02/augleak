"use client";

import { useState } from "react";
import { DATA } from "@/data/paper";

const methods = [["sscd", "SSCD"], ["dinov2_s14", "DINOv2"]] as const;
const levels = ["weak", "medium", "strong"] as const;

export function PairedExposure() {
  const [level, setLevel] = useState<(typeof levels)[number]>("medium");

  return (
    <section id="paired" className="wrap grid scroll-mt-24 items-center gap-10 border-b border-[var(--line)] py-16 lg:grid-cols-[minmax(0,0.75fr)_minmax(0,1.25fr)] lg:gap-14">
      <div>
        <h2 className="head head-l">Same test photos. Different winner.</h2>
        <p className="lede mt-5">
          We swapped 400 training images for edited versions of the test photos.
          The number of examples per class stayed fixed. With medium edits, the two classifiers switched places.
        </p>
        <p className="small mt-4">CIFAR-Aug · 2,000 original queries · 5 folds · 10 randomisations · cosine 1-NN</p>
      </div>
      <div className="sheet min-w-0 p-5 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="head head-s">Accuracy by edit strength</h3>
          <div className="seg" role="group" aria-label="Training image edit strength">
            {levels.map((v) => (
              <button type="button" key={v} aria-pressed={v === level} onClick={() => setLevel(v)}>
                {v[0].toUpperCase() + v.slice(1)}
              </button>
            ))}
          </div>
        </div>
        <div aria-live="polite">
          {methods.map(([id, name]) => {
            const result = DATA.paired[id + "/" + level];
            return (
              <div key={id} className="mt-7">
                <div className="flex items-baseline justify-between gap-3">
                  <strong>{name}</strong>
                  <span className="num font-semibold text-[var(--mark)]">+{(result.exposed - result.clean).toFixed(2)} pts</span>
                </div>
                {([["Unseen source", result.clean, "var(--train)"], ["Sibling in training", result.exposed, "var(--mark)"]] as const).map(([label, score, color]) => (
                  <div key={label} className="mt-3 grid grid-cols-[7.5rem_minmax(0,1fr)_3.8rem] items-center gap-2 text-sm">
                    <span>{label}</span>
                    <div aria-hidden="true" className="h-2.5 overflow-hidden rounded-sm bg-[var(--line)]">
                      <div className="h-full rounded-sm" style={{ width: score + "%", background: color }} />
                    </div>
                    <span className="num text-right">{score.toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

