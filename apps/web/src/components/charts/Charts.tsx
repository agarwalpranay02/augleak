"use client";
// Charts drawn at real pixel size with d3 scales and shapes, rendered as React SVG.
// Colour carries meaning only: reported = grease red, true/fresh = train teal, group split = violet.
import { area, curveMonotoneX, line } from "d3-shape";
import { scaleLinear, scaleLog } from "d3-scale";
import { useEffect, useRef, useState, type ReactNode } from "react";

export function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.floor(e.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

export interface Pt { x: number; y: number; lo?: number; hi?: number }
export interface Series { id: string; label: string; color: string; points: Pt[]; dashed?: boolean; endLabel?: string }

const pctTick = (v: number) => `${Math.round(v * 100)}%`;

/** Lines with confidence bands and direct end labels (no legend box needed). */
export function LineChart({ series, height = 260, xLog2 = false, xTicks, xLabel, yDomain, yFormat = pctTick, title, children }: {
  series: Series[]; height?: number; xLog2?: boolean; xTicks?: number[]; xLabel?: string; yDomain?: [number, number];
  yFormat?: (v: number) => string; title: string; children?: ReactNode;
}) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const narrow = w < 420;
  const longest = Math.max(...series.map((s) => (s.endLabel ?? s.label).length));
  const m = { t: 12, r: narrow ? 12 : Math.min(190, Math.max(70, Math.round(longest * 7.4) + 18)), b: xLabel ? 44 : 28, l: 44 };
  const all = series.flatMap((s) => s.points);
  const xs = all.map((p) => p.x);
  const x = (xLog2 ? scaleLog().base(2) : scaleLinear()).domain([Math.min(...xs), Math.max(...xs)]).range([m.l, Math.max(m.l + 10, w - m.r)]);
  const lo = yDomain?.[0] ?? Math.max(0, Math.floor((Math.min(...all.map((p) => p.lo ?? p.y)) - 0.03) * 10) / 10);
  const hi = yDomain?.[1] ?? Math.min(1, Math.ceil((Math.max(...all.map((p) => p.hi ?? p.y)) + 0.02) * 10) / 10);
  const y = scaleLinear().domain([lo, hi]).range([height - m.b, m.t]);
  const ln = line<Pt>().x((p) => x(p.x)).y((p) => y(p.y)).curve(curveMonotoneX);
  const band = area<Pt>().x((p) => x(p.x)).y0((p) => y(p.lo ?? p.y)).y1((p) => y(p.hi ?? p.y)).curve(curveMonotoneX);
  const yt = y.ticks(5);
  // end labels: nudge apart so they never overlap
  const ends = series.map((s) => ({ s, y: y(s.points[s.points.length - 1].y) })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 15) ends[i].y = ends[i - 1].y + 15;
  return (
    <figure ref={ref} className="relative w-full" style={{ minHeight: height }}>
      {w > 0 && (
        <svg width={w} height={height} role="img" aria-label={title}>
          {yt.map((t) => (
            <g key={t}>
              <line x1={m.l} x2={w - m.r} y1={y(t)} y2={y(t)} stroke="var(--line-2)" />
              <text x={m.l - 8} y={y(t)} dy="0.32em" textAnchor="end" fontSize="12" fill="var(--ink-3)" className="num">{yFormat(t)}</text>
            </g>
          ))}
          {(xTicks ?? x.ticks(5)).map((t) => (
            <text key={t} x={x(t)} y={height - m.b + 18} textAnchor="middle" fontSize="12" fill="var(--ink-3)" className="num">{t}</text>
          ))}
          {xLabel && <text x={(m.l + w - m.r) / 2} y={height - 6} textAnchor="middle" fontSize="12.5" fill="var(--ink-2)">{xLabel}</text>}
          {series.map((s) => (
            <g key={s.id}>
              {s.points.some((p) => p.lo !== undefined) && <path d={band(s.points) ?? ""} fill={s.color} opacity={0.14} />}
              <path d={ln(s.points) ?? ""} fill="none" stroke={s.color} strokeWidth={2.4} strokeDasharray={s.dashed ? "5 4" : undefined} />
              {s.points.map((p) => <circle key={p.x} cx={x(p.x)} cy={y(p.y)} r={3.2} fill="var(--sheet)" stroke={s.color} strokeWidth={2} />)}
            </g>
          ))}
          {!narrow && ends.map(({ s, y: yy }) => (
            <text key={s.id} x={w - m.r + 10} y={yy} dy="0.32em" fontSize="12.5" fontWeight={600} fill={s.color}>{s.endLabel ?? s.label}</text>
          ))}
          {children}
        </svg>
      )}
      {narrow && (
        <figcaption className="mt-2 flex flex-wrap gap-x-4 gap-y-1 tiny">
          {series.map((s) => <span key={s.id} className="inline-flex items-center gap-1.5"><span className="inline-block h-[3px] w-4" style={{ background: s.color }} />{s.label}</span>)}
        </figcaption>
      )}
    </figure>
  );
}

export interface Dumbbell { label: string; sub?: string; from: number; to: number; fromLabel?: string; toLabel?: string }

/** One row per setting: a line from the true accuracy (teal) to the reported one (red). Direction shows the sign of the error. */
export function DumbbellChart({ rows, title, domain = [0.3, 1], fromName = "true", toName = "reported" }: {
  rows: Dumbbell[]; title: string; domain?: [number, number]; fromName?: string; toName?: string;
}) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const labelW = w < 520 ? 0 : 190;
  const rowH = w < 520 ? 52 : 34;
  const h = rows.length * rowH + 30;
  const x = scaleLinear().domain(domain).range([labelW + 14, Math.max(labelW + 60, w - 50)]);
  return (
    <figure ref={ref} className="w-full">
      {w > 0 && (
        <svg width={w} height={h} role="img" aria-label={title}>
          {x.ticks(6).map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={4} y2={h - 22} stroke="var(--line-2)" />
              <text x={x(t)} y={h - 6} textAnchor="middle" fontSize="12" fill="var(--ink-3)" className="num">{pctTick(t)}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const cy = i * rowH + (w < 520 ? 34 : 18);
            const up = r.to >= r.from;
            const gap = Math.round(100 * (r.to - r.from));
            return (
              <g key={r.label + (r.sub ?? "")}>
                {labelW > 0
                  ? <text x={0} y={cy} dy="0.32em" fontSize="13.5" fill="var(--ink)">{r.label}{r.sub && <tspan fill="var(--ink-3)"> {r.sub}</tspan>}</text>
                  : <text x={x.range()[0]} y={cy - 16} fontSize="13" fill="var(--ink)">{r.label}{r.sub && <tspan fill="var(--ink-3)"> {r.sub}</tspan>}</text>}
                <line x1={x(r.from)} x2={x(r.to)} y1={cy} y2={cy} stroke={up ? "var(--mark)" : "var(--test)"} strokeWidth={2.5} />
                <circle cx={x(r.from)} cy={cy} r={5.5} fill="var(--train)" />
                <circle cx={x(r.to)} cy={cy} r={5.5} fill="var(--sheet)" stroke="var(--mark)" strokeWidth={2.5} />
                <text x={Math.max(x(r.from), x(r.to)) + 10} y={cy} dy="0.32em" fontSize="12.5" fontWeight={600} fill={up ? "var(--mark)" : "var(--test)"} className="num">{gap > 0 ? "+" : ""}{gap}</text>
              </g>
            );
          })}
        </svg>
      )}
      <figcaption className="mt-1 flex flex-wrap gap-x-5 gap-y-1 tiny">
        <span className="inline-flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-full bg-[var(--train)]" />{fromName}</span>
        <span className="inline-flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-full border-2 border-[var(--mark)]" />{toName}</span>
        <span>numbers: points of error</span>
      </figcaption>
    </figure>
  );
}

/** Precision–recall curves on a square plot. */
export function PRChart({ curves, title, highlight }: { curves: { id: string; label: string; color: string; pts: [number, number][]; width?: number; dashed?: boolean }[]; title: string; highlight?: string }) {
  const [ref, w] = useWidth<HTMLDivElement>();
  const size = Math.min(w, 420);
  const m = { t: 10, r: 10, b: 40, l: 44 };
  const x = scaleLinear().domain([0, 1]).range([m.l, size - m.r]);
  const y = scaleLinear().domain([0, 1]).range([size - m.b, m.t]);
  const ln = line<[number, number]>().x((p) => x(p[0])).y((p) => y(p[1]));
  return (
    <figure ref={ref} className="w-full">
      {w > 0 && (
        <svg width={size} height={size} role="img" aria-label={title}>
          {[0, 0.25, 0.5, 0.75, 1].map((t) => (
            <g key={t}>
              <line x1={x(0)} x2={x(1)} y1={y(t)} y2={y(t)} stroke="var(--line-2)" />
              <text x={m.l - 8} y={y(t)} dy="0.32em" textAnchor="end" fontSize="12" fill="var(--ink-3)">{t}</text>
              <text x={x(t)} y={size - m.b + 18} textAnchor="middle" fontSize="12" fill="var(--ink-3)">{t}</text>
            </g>
          ))}
          <text x={(m.l + size - m.r) / 2} y={size - 4} textAnchor="middle" fontSize="12.5" fill="var(--ink-2)">pair recall</text>
          <text transform={`translate(12 ${(m.t + size - m.b) / 2}) rotate(-90)`} textAnchor="middle" fontSize="12.5" fill="var(--ink-2)">pair precision</text>
          {curves.map((c) => (
            <path key={c.id} d={ln(c.pts) ?? ""} fill="none" stroke={c.color} strokeWidth={c.id === highlight ? 3.2 : c.width ?? 1.8}
              strokeDasharray={c.dashed ? "5 4" : undefined} opacity={highlight && c.id !== highlight ? 0.55 : 1} />
          ))}
        </svg>
      )}
    </figure>
  );
}

/** Scales a value 0..1 into a sequential teal ramp for heatmap cells (text stays ink). */
export function heat(v: number): string {
  const a = Math.max(0, Math.min(1, v));
  return `color-mix(in oklab, var(--train) ${Math.round(a * 48)}%, var(--sheet))`;
}
