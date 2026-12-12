"""Query all augmented brinjal v2 images using each original photograph."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch

import backbones
from extract import run


def evaluate(queries, gallery, query_ids, gallery_ids):
    def norm(x):
        x = x.astype(np.float32)
        return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    order = np.argsort(-(norm(queries) @ norm(gallery).T), axis=1, kind="stable")
    correct = gallery_ids[order] == query_ids[:, None]
    assert np.all(correct.sum(axis=1) == 15)
    precision = correct.cumsum(axis=1) / np.arange(1, len(gallery) + 1)
    p_ap = (precision * correct).sum(axis=1) / 15
    return p_ap, dict(top1=float(correct[:, 0].mean()), map=float(p_ap.mean()),
                all15=float(correct[:, :15].all(axis=1).mean()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--features", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dino-repo", type=Path, help="Optional local official DINOv2 checkout")
    args = p.parse_args()
    paths = sorted(args.raw.rglob("*_Original.jpg"))
    ids = np.array([f"{f.parent.name}/{f.stem.split('_')[-2]}" for f in paths])
    with args.manifest.open(newline="") as f:
        gallery_ids = np.array([row["group"] for row in csv.DictReader(f)])
    assert len(paths) == len(set(ids)) == 850 and len(gallery_ids) == 12750
    summary = dict(queries=len(paths), gallery=len(gallery_ids), methods={})
    by_query = {}
    for model in ("sscd", "dinov2_s14"):
        if model == "dinov2_s14" and args.dino_repo:
            tower = torch.hub.load(str(args.dino_repo), "dinov2_vits14", source="local")
            tower = backbones.Wrapped(tower, backbones.IMAGENET_MEAN, backbones.IMAGENET_STD).eval()
        else:
            tower = backbones.load(model)
        q, _ = run(tower, paths, 224, False, False)
        gallery = np.load(args.features / f"leafB_{model}_224.npz")["feat"]
        by_query[model], summary["methods"][model] = evaluate(q, gallery, ids, gallery_ids)
        print(model, summary["methods"][model], flush=True)
    # Queries share a fixed gallery. Resample paired query differences within each class.
    d = by_query["sscd"] - by_query["dinov2_s14"]
    rng = np.random.default_rng(2026)
    strata = np.array([f.parent.name for f in paths])
    totals = np.zeros(10000)
    for label in np.unique(strata):
        values = d[strata == label]
        totals += rng.choice(values, (len(totals), len(values)), replace=True).sum(axis=1)
    summary["paired_map_difference"] = dict(mean=float(d.mean()),
        interval95=np.quantile(totals / len(d), [0.025, 0.975]).tolist(), replicates=len(totals))
    summary["query_ap"] = {m: v.tolist() for m, v in by_query.items()}
    args.out.write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()

