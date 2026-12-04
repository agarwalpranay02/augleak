"use client";
// The hero: one released dataset laid out as a contact sheet. Each row is one photograph and its
// edited copies (original, flip, rotate, CLAHE, grayscale, black-hat). A random 80/20 split marks
// some frames as test; grease-pencil loops then join each test frame to a copy of it in training.
import { useEffect, useState } from "react";

const EDITS = ["Original", "Flip", "Rotate", "CLAHE", "Gray", "Black-hat"];
const ROWS = 3, COLS = 6, S = 86, G = 10, X0 = 92, Y0 = 68, VG = 46;
// a fixed draw of a random 80/20 split (4 of 18 frames held out), so the picture is the same for everyone
const TEST: [number, number][] = [[0, 4], [1, 1], [2, 3], [2, 5]];
const SIB: Record<string, number> = { "0,4": 0, "1,1": 3, "2,3": 0, "2,5": 2 };

const fx = (c: number) => X0 + c * (S + G);
const fy = (r: number) => Y0 + r * (S + VG);

export function ContactSheet() {
  const [go, setGo] = useState(false);
  useEffect(() => { const t = setTimeout(() => setGo(true), 450); return () => clearTimeout(t); }, []);
  const isTest = (r: number, c: number) => TEST.some(([a, b]) => a === r && b === c);
  const W = X0 + COLS * (S + G) + 8, H = Y0 + ROWS * (S + VG) - 6;
  return (
    <figure className="sheet-lift overflow-hidden p-3 sm:p-4">
      <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img"
        aria-label="A contact sheet of three leaf photographs, each released with five edited copies. Four frames are held out for testing, and each of them is linked to an edited copy of the same photograph in the training set.">
        {EDITS.map((e, c) => <text key={e} x={fx(c) + S / 2} y={16} textAnchor="middle" fontSize="12.5" fill="var(--ink-3)">{e}</text>)}
        {Array.from({ length: ROWS }, (_, r) => (
          <g key={r}>
            <text x={0} y={fy(r) + S / 2 - 6} fontSize="12.5" fill="var(--ink-2)" fontWeight={600}>Photo {r + 1}</text>
            <text x={0} y={fy(r) + S / 2 + 10} fontSize="11.5" fill="var(--ink-3)">6 files</text>
            {Array.from({ length: COLS }, (_, c) => {
              const t = isTest(r, c);
              return (
                <g key={c}>
                  <image href={`/sheet/s${r}v${c}.jpg`} x={fx(c)} y={fy(r)} width={S} height={S} preserveAspectRatio="xMidYMid slice" />
                  <rect x={fx(c)} y={fy(r)} width={S} height={S} fill="none"
                    stroke={go ? (t ? "var(--test)" : "var(--train)") : "transparent"} strokeWidth={t ? 4 : 2}
                    style={{ transition: `stroke 0.4s ${0.05 * (r * COLS + c)}s` }} />
                  <text x={fx(c) + 4} y={fy(r) + S + 13} fontSize="10.5" fill={go ? (t ? "var(--test)" : "var(--train)") : "var(--ink-3)"} fontWeight={600}
                    style={{ transition: `fill 0.4s ${0.05 * (r * COLS + c)}s` }}>
                    {go ? (t ? "test" : "train") : `${r * COLS + c + 1}`}
                  </text>
                </g>
              );
            })}
          </g>
        ))}
        {go && TEST.map(([r, c], i) => {
          const s = SIB[`${r},${c}`];
          const ax = fx(c) + S / 2, bx = fx(s) + S / 2, yy = fy(r) - 3;
          const lift = 34; // stays inside the gap above the row
          const d = `M ${ax} ${yy} C ${ax} ${yy - lift}, ${bx} ${yy - lift}, ${bx} ${yy}`;
          const delay = 1.25 + i * 0.35;
          return (
            <g key={i}>
              <ellipse cx={fx(c) + S / 2} cy={fy(r) + S / 2} rx={S / 2 + 7} ry={S / 2 + 5} fill="none" stroke="var(--mark)" strokeWidth={3}
                className="pencil" style={{ ["--len" as string]: 300, animationDelay: `${delay}s` }} />
              <path d={d} fill="none" stroke="var(--mark)" strokeWidth={3} strokeLinecap="round"
                className="pencil" style={{ ["--len" as string]: 420, animationDelay: `${delay + 0.25}s` }} />
              <circle cx={bx} cy={yy} r={4.5} fill="var(--mark)" style={{ opacity: 0, animation: `appear 0.2s ${delay + 0.95}s forwards` }} />
            </g>
          );
        })}
      </svg>
      <figcaption className="small mt-2 px-1">
        One release, three photographs, six files each. A random 80/20 split holds out four frames <span className="tag tag-test">test</span>, and every one of them has a copy in <span className="tag tag-train">train</span>, circled in red.
      </figcaption>
    </figure>
  );
}
