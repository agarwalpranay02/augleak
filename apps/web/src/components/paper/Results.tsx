"use client";
import { useState } from "react";
import { DumbbellChart, LineChart, type Series } from "@/components/charts/Charts";
import { BACKBONES, DATA, m, pt, PROBES, STRENGTHS } from "@/data/paper";

function Seg<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <div>
      <p className="tiny mb-1.5">{label}</p>
      <div className="seg" role="group" aria-label={label}>
        {options.map(([v, l]) => <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>{l}</button>)}
      </div>
    </div>
  );
}

type St = keyof typeof STRENGTHS; type Pr = keyof typeof PROBES; type Bb = "mobilenetv3" | "clip_b32";

export function InflationExplorer() {
  const [bb, setBb] = useState<Bb>("mobilenetv3");
  const [st, setSt] = useState<St>("medium");
  const [pr, setPr] = useState<Pr>("knn1");
  const rows = DATA.inflation[bb].curves[`${st}/${pr}`];
  const series: Series[] = [
    { id: "rep", label: "reported (random split)", endLabel: "reported", color: "var(--mark)", points: rows.map((r) => pt(r.k, r.reported)) },
    { id: "fresh", label: "same model on fresh photographs", endLabel: "fresh photos", color: "var(--train)", points: rows.map((r) => pt(r.k, r.fresh)) },
    { id: "grp", label: "group split", endLabel: "group split", color: "var(--test)", dashed: true, points: rows.map((r) => pt(r.k, r.group)) },
  ];
  const last = rows[rows.length - 1];
  const gap = 100 * (m(last.reported) - m(last.fresh));
  return (
    <div>
      <div className="flex flex-wrap gap-x-6 gap-y-4">
        <Seg label="Backbone (frozen)" value={bb} onChange={setBb} options={[["mobilenetv3", "MobileNetV3"], ["clip_b32", "CLIP ViT-B/32"]]} />
        <Seg label="Edits in the release" value={st} onChange={setSt} options={[["weak", "Weak"], ["medium", "Medium"], ["strong", "Strong"]]} />
        <Seg label="Classifier" value={pr} onChange={setPr} options={[["knn1", "1-NN"], ["linear", "Linear probe"]]} />
      </div>
      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_260px]">
        <LineChart title={`Accuracy against versions per photograph, ${BACKBONES[bb]}, ${STRENGTHS[st]}, ${PROBES[pr]}`} series={series} xLog2 xTicks={[1, 2, 4, 8, 16]}
          xLabel="versions per photograph, k" height={330} />
        <div className="sheet content-start p-5">
          <p className="small">At k = 16 the random split is off by</p>
          <p className={`head mt-1 text-[64px] leading-none num ${gap >= 0 ? "text-[var(--mark)]" : "text-[var(--test)]"}`}>{gap >= 0 ? "+" : "−"}{Math.abs(gap).toFixed(0)}</p>
          <p className="small">points: it reports {(100 * m(last.reported)).toFixed(1)}% where the same model gets {(100 * m(last.fresh)).toFixed(1)}% on fresh photographs.</p>
          <p className="tiny mt-4">{gap >= 0 ? "Overstated: test images have close copies in training." : "Understated: the test copies are distorted and harder than real photographs."} Bands are 95% intervals over {DATA.inflation[bb].seeds} seeds; CIFAR-Aug, 2,000 photographs.</p>
        </div>
      </div>
    </div>
  );
}

export function SizeTable() {
  const S = DATA.inflation.mobilenetv3.size;
  return (
    <div className="scroll-x">
      <table className="tbl min-w-[560px]">
        <thead><tr><th>Edits</th><th>Classifier</th><th className="n">500 photographs</th><th className="n">1,000</th><th className="n">2,000</th></tr></thead>
        <tbody>
          {(["weak", "medium", "strong"] as St[]).flatMap((st) => (["linear", "knn1"] as Pr[]).map((pr) => (
            <tr key={st + pr}>
              <td>{STRENGTHS[st]}</td><td>{PROBES[pr]}</td>
              {S[`${st}/${pr}`].map((c) => {
                const g = 100 * (m(c.reported) - m(c.fresh));
                return <td key={c.n_src} className="n">{(100 * m(c.reported)).toFixed(1)} / {(100 * m(c.fresh)).toFixed(1)} <span className={`ml-1 font-semibold ${g >= 0.5 ? "text-[var(--mark)]" : g <= -0.5 ? "text-[var(--test)]" : "faint"}`}>{Math.abs(g) < 0.5 ? "0" : `${g > 0 ? "+" : "−"}${Math.abs(g).toFixed(0)}`}</span></td>;
              })}
            </tr>
          )))}
        </tbody>
      </table>
      <p className="tiny mt-2">Reported / true accuracy in %, k = 16, MobileNetV3. Smaller releases are inflated more.</p>
    </div>
  );
}

export function RealReleases() {
  const [pr, setPr] = useState<Pr>("linear");
  const name = (b: string) => (b === "mobilenetv3" ? "MobileNetV3" : b === "effnet_b0" ? "EfficientNet-B0" : "CLIP ViT-B/32");
  const rows = DATA.real.filter((r) => r.probe === pr).map((r) => ({ label: r.release, sub: name(r.backbone), from: m(r.group), to: m(r.random) }));
  return (
    <div>
      <Seg label="Classifier" value={pr} onChange={setPr} options={[["linear", "Linear probe"], ["knn1", "1-NN"]]} />
      <div className="mt-6">
        <DumbbellChart rows={rows} title="Group-split accuracy against random-split accuracy on real releases" domain={[0.6, 1]} fromName="split by true group (photograph or patient)" toName="random image-level split" />
      </div>
    </div>
  );
}

export function ExploitChart() {
  const sets = Object.keys(DATA.exploit);
  const [ds, setDs] = useState(sets[0]);
  const [pr, setPr] = useState<Pr>("linear");
  const d = DATA.exploit[ds][pr];
  const xs = d.points.map((p) => p.x);
  const series: Series[] = [
    { id: "acc", label: "random split, by closeness of the nearest training copy", endLabel: "random split", color: "var(--mark)", points: d.points.map((p) => ({ x: p.x, y: p.acc, lo: p.lo, hi: p.hi })) },
    { id: "grp", label: "group split (reference)", endLabel: "group split", color: "var(--test)", dashed: true, points: [{ x: Math.min(...xs), y: d.group }, { x: Math.max(...xs), y: d.group }] },
  ];
  return (
    <div>
      <div className="flex flex-wrap gap-x-6 gap-y-4">
        <Seg label="Release" value={ds} onChange={setDs} options={sets.map((s) => [s, s] as [string, string])} />
        <Seg label="Classifier" value={pr} onChange={setPr} options={[["linear", "Linear probe"], ["knn1", "1-NN"]]} />
      </div>
      <div className="mt-6">
        <LineChart title="Test accuracy against cosine similarity to the closest training copy" series={series} xLabel="cosine similarity to the closest training copy (model's own features)" height={300} />
      </div>
    </div>
  );
}

export function FinetuneTable() {
  const label: Record<string, string> = { "cifar-aug-medium-k8": "CIFAR-Aug, medium edits", "cifar-aug-weak-k8": "CIFAR-Aug, weak edits", leafB: "Leaf-B" };
  const keys = Array.from(new Set(DATA.finetune.map((r) => `${r.dataset}|${r.backbone}`)));
  const f = (v: [number, number] | null) => (v ? `${(100 * v[0]).toFixed(1)}` : "–");
  return (
    <div className="scroll-x">
      <table className="tbl min-w-[620px]">
        <thead><tr><th>Release</th><th>Network (fine-tuned)</th><th className="n">Random split reports</th><th className="n">Group split</th><th className="n">Fresh photographs</th><th className="n">Seeds</th></tr></thead>
        <tbody>
          {keys.map((k) => {
            const [ds, bb] = k.split("|");
            const r = DATA.finetune.find((x) => x.dataset === ds && x.backbone === bb && x.split === "random")!;
            const g = DATA.finetune.find((x) => x.dataset === ds && x.backbone === bb && x.split === "group")!;
            return (
              <tr key={k}>
                <td>{label[ds] ?? ds}</td><td>{bb === "clip_b32_vit" ? "CLIP ViT-B/32" : bb === "effnet_b0" ? "EfficientNet-B0" : "MobileNetV3-L"}</td>
                <td className="n font-semibold text-[var(--mark)]">{f(r.acc)}</td><td className="n">{f(g.acc)}</td><td className="n text-[var(--train)]">{f(r.fresh)}</td><td className="n">{r.seeds}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="tiny mt-2">Accuracy in %, mean over seeds. End-to-end fine-tuning does not remove the leak: it memorises the copies.</p>
    </div>
  );
}
