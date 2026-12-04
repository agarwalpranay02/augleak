"use client";
import { useState } from "react";
import { DumbbellChart } from "@/components/charts/Charts";
import { DATA, m, PROBES } from "@/data/paper";

const ST = [["weak", "weak edits"], ["medium", "medium edits"], ["strong", "strong edits"]] as const;
const BB = [["mobilenetv3", "MobileNetV3"], ["clip_b32", "CLIP ViT-B/32"]] as const;

export function HomeInflation() {
  const [probe, setProbe] = useState<"linear" | "knn1">("knn1");
  const rows = BB.flatMap(([b, bn]) => ST.map(([s, sn]) => {
    const r = DATA.inflation[b].curves[`${s}/${probe}`].find((x) => x.k === 16)!;
    return { label: bn, sub: sn, from: m(r.fresh), to: m(r.reported) };
  }));
  return (
    <div className="min-w-0">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="small">CIFAR-Aug, 2,000 photographs × 16 versions. Frozen features, {PROBES[probe].toLowerCase()}.</p>
        <div className="seg" role="group" aria-label="Classifier">
          {(["knn1", "linear"] as const).map((p) => <button key={p} type="button" aria-pressed={probe === p} onClick={() => setProbe(p)}>{p === "knn1" ? "1-NN" : "Linear probe"}</button>)}
        </div>
      </div>
      <div className="mt-5">
        <DumbbellChart rows={rows} title="True accuracy on fresh photographs against the accuracy a random split reports" domain={[0.3, 1]} fromName="true accuracy (fresh photographs)" toName="reported by a random split" />
      </div>
    </div>
  );
}
