"use client";
// The three propositions of the paper as calculators. All formulas are exact (hypergeometric), as in research/src/leaklib.py.
import { useMemo, useState } from "react";
import { LineChart } from "@/components/charts/Charts";

const lgam = (x: number): number => {
  // Lanczos approximation of log Γ(x)
  const g = 7, c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - lgam(1 - x);
  x -= 1; let a = c[0]; const t = x + g + 0.5;
  for (let i = 1; i < g + 2; i++) a += c[i] / (x + i);
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
};
const lchoose = (n: number, k: number) => lgam(n + 1) - lgam(k + 1) - lgam(n - k + 1);

/** Proposition 1: P(at least one sibling in train) for a test image of a size-k group. */
export function exposure(N: number, nTrain: number, k: number): number {
  if (k <= 1) return 0;
  if (nTrain > N - k) return 1;
  return 1 - Math.exp(lchoose(N - k, nTrain) - lchoose(N - 1, nTrain));
}

const fmt = (q: number) => (q > 0.9999 && q < 1 ? `${(100 * q).toFixed(4)}%` : `${(100 * q).toFixed(q > 0.999 ? 2 : 1)}%`);

function Slider({ id, label, value, min, max, step = 1, onChange, show }: { id: string; label: string; value: number; min: number; max: number; step?: number; onChange: (v: number) => void; show: string }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="label mb-0">{label}</label>
        <output htmlFor={id} className="num text-[16px] font-semibold">{show}</output>
      </div>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))}
        className="mt-2 w-full accent-[var(--mark)]" />
    </div>
  );
}

export function ExposureCalc() {
  const [G, setG] = useState(1000);
  const [k, setK] = useState(8);
  const [rho, setRho] = useState(0.2);
  const N = G * k, n = Math.round(N * (1 - rho));
  const q = exposure(N, n, k);
  const approx = 1 - rho ** (k - 1);
  const curve = useMemo(() => Array.from({ length: 16 }, (_, i) => i + 1).map((kk) => ({ x: kk, y: exposure(G * kk, Math.round(G * kk * (1 - rho)), kk) })), [G, rho]);
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
      <div className="grid content-start gap-5">
        <Slider id="g" label="Source photographs" value={G} min={50} max={5000} step={50} onChange={setG} show={G.toLocaleString()} />
        <Slider id="k" label="Versions per photograph, k" value={k} min={1} max={32} onChange={setK} show={String(k)} />
        <Slider id="rho" label="Test share, ρ" value={rho} min={0.05} max={0.5} step={0.05} onChange={setRho} show={`${Math.round(rho * 100)}%`} />
        <div className="sheet p-5">
          <p className="head text-[56px] leading-none text-[var(--mark)] num">{fmt(q)}</p>
          <p className="small mt-2">of test images have at least one version of their photograph in the training set ({N.toLocaleString()} images, {n.toLocaleString()} in training).</p>
          <p className="tiny mt-3">Approximation 1 − ρ<sup>k−1</sup> = {fmt(approx)}. Growing the dataset does not help: exposure depends on k and ρ, not on size.</p>
        </div>
      </div>
      <LineChart title="Exposure against the number of versions per photograph" xLabel="versions per photograph, k" xTicks={[1, 2, 4, 6, 8, 10, 12, 14, 16]}
        yDomain={[0, 1]} series={[{ id: "q", label: "exposed test images", color: "var(--mark)", points: curve }]} height={300} />
    </div>
  );
}

export function DecompCalc() {
  const [q, setQ] = useState(0.99);
  const [aL, setAL] = useState(0.98);
  const [aU, setAU] = useState(0.7);
  const rep = q * aL + (1 - q) * aU;
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
      <div className="grid content-start gap-5">
        <Slider id="q2" label="Exposed share of the test set, q" value={q} min={0} max={1} step={0.01} onChange={setQ} show={`${Math.round(q * 100)}%`} />
        <Slider id="al" label="Accuracy on exposed images, a_L" value={aL} min={0} max={1} step={0.01} onChange={setAL} show={`${Math.round(aL * 100)}%`} />
        <Slider id="au" label="Accuracy on new photographs, a_U" value={aU} min={0} max={1} step={0.01} onChange={setAU} show={`${Math.round(aU * 100)}%`} />
      </div>
      <div className="sheet grid content-center gap-6 p-6 sm:grid-cols-2">
        <div>
          <p className="small">A random split reports</p>
          <p className="head text-[56px] leading-none text-[var(--mark)] num">{(100 * rep).toFixed(1)}%</p>
        </div>
        <div>
          <p className="small">New photographs would get</p>
          <p className="head text-[56px] leading-none text-[var(--train)] num">{(100 * aU).toFixed(1)}%</p>
        </div>
        <p className="small sm:col-span-2">
          reported = q·a<sub>L</sub> + (1 − q)·a<sub>U</sub>. The reported number moves by only {(100 * (1 - q)).toFixed(1)} points for each point of real accuracy, so with q near 100% it says almost nothing about new photographs. If heavy edits make exposed images harder than real ones (a<sub>L</sub> &lt; a<sub>U</sub>), the error flips sign.
        </p>
      </div>
    </div>
  );
}

export function FragCalc() {
  const [m, setM] = useState(2);
  const [rho, setRho] = useState(0.2);
  const leak = 1 - rho ** (m - 1);
  // pairwise recall when a k=16 group is cut into m equal fragments
  const k = 16, piece = (i: number) => Math.floor((i * m) / k);
  const sizes = Array.from({ length: m }, (_, j) => Array.from({ length: k }, (_, i) => i).filter((i) => piece(i) === j).length);
  const pairRecall = sizes.reduce((a, s) => a + (s * (s - 1)) / 2, 0) / ((k * (k - 1)) / 2);
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
      <div className="grid content-start gap-5">
        <Slider id="m" label="Pieces a detector cuts one group into, m" value={m} min={1} max={8} onChange={setM} show={String(m)} />
        <Slider id="rho3" label="Test share, ρ" value={rho} min={0.05} max={0.5} step={0.05} onChange={setRho} show={`${Math.round(rho * 100)}%`} />
      </div>
      <div className="sheet p-6">
        <div className="flex flex-wrap gap-2" aria-hidden="true">
          {Array.from({ length: 16 }, (_, i) => (
            <span key={i} className="inline-block h-7 w-7 rounded-sm" style={{ background: `color-mix(in oklab, var(--train) ${30 + ((piece(i) * 47) % 60)}%, var(--sheet))`, marginLeft: i > 0 && piece(i) !== piece(i - 1) ? 10 : 0 }} />
          ))}
        </div>
        <p className="tiny mt-2">One photograph&apos;s 16 versions, cut into {m} detected piece{m > 1 ? "s" : ""}.</p>
        <p className="head mt-5 text-[56px] leading-none text-[var(--mark)] num">{(100 * leak).toFixed(1)}%</p>
        <p className="small mt-2">
          chance that a test image of this photograph still has a version in training after a split by detected groups, though the detector found {Math.round(pairRecall * 100)}% of the copy pairs (pieces as equal as possible). Removing leakage needs complete groups, not pairs.
        </p>
      </div>
    </div>
  );
}
