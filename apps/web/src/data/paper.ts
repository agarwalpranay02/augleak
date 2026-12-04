// Typed access to every result of the paper, exported from research/results by research/src/export_web.py.
import raw from "./paper.json";

export type MS = [number, number] | null; // mean, 95% half-width
export interface InfRow { k: number; reported: MS; fresh: MS; group: MS; exposure: MS; exposure_theory: number }
export interface Backbone { curves: Record<string, InfRow[]>; size: Record<string, { n_src: number; reported: MS; fresh: MS }[]>; seeds: number }
export interface RealRow { release: string; backbone: string; probe: string; random: MS; group: MS; exposure: MS; n: number; groups: number; k: number | null }
export interface ExplPt { x: number; acc: number; lo: number; hi: number; n: number }
export interface DetMethod { name: string; ap: number; curve: [number, number][]; at: Record<string, { hit: number; false_link: number; residual: number; precision: number; recall: number }>; variants: Record<string, number> | null }
export interface ProtRow { release: string; views: string; naive?: ProtCell; dgroup?: ProtCell; filter?: ProtCell }
export interface ProtCell { lp: number; nn: number; exposed: number; kept: number }
export interface FtRow { dataset: string; backbone: string; split: string; acc: MS; fresh: MS; seeds: number }

export interface PaperData {
  inflation: Record<"mobilenetv3" | "clip_b32", Backbone>;
  real: RealRow[];
  exploit: Record<string, Record<"linear" | "knn1", { points: ExplPt[]; group: number }>>;
  detect: Record<string, Record<string, DetMethod>>;
  protocols: ProtRow[];
  audits: Record<string, Record<string, unknown>>;
  finetune: FtRow[];
  second_judge?: { pairs: number; decided: number; agreement: number; kappa: number };
}

export const DATA = raw as unknown as PaperData;

export const BACKBONES = { mobilenetv3: "MobileNetV3-L (ImageNet)", clip_b32: "CLIP ViT-B/32 (LAION-400M)", effnet_b0: "EfficientNet-B0 (ImageNet)" } as const;
export const STRENGTHS = { weak: "Weak edits", medium: "Medium edits", strong: "Strong edits" } as const;
export const PROBES = { linear: "Linear probe", knn1: "1-nearest neighbour" } as const;

export const m = (v: MS) => (v ? v[0] : NaN);
export const pt = (x: number, v: MS) => ({ x, y: v ? v[0] : NaN, lo: v ? v[0] - v[1] : undefined, hi: v ? v[0] + v[1] : undefined });
export const p1 = (x: number, d = 1) => `${(100 * x).toFixed(d)}%`;
