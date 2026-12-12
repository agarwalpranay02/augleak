"""Evaluate uncalibrated embedding cosine scores and recovery of known source groups.

Run from the research directory after gpu/run_all.py. --root locates the experiment
directory. Each cosine bin is 1e-4 wide. Every unordered pair contributes once.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch


def cosine_ap(features, groups):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    vec = torch.nn.functional.normalize(torch.as_tensor(features, dtype=torch.float32, device=device))
    bins = 20001
    positives = np.zeros(bins, dtype=np.int64)
    total = np.zeros_like(positives)
    for start in range(0, len(vec), 128):
        scores = (vec[start:start + 128] @ vec.T).cpu().numpy()
        for i, row in enumerate(scores, start):
            idx = np.floor((np.clip(row[i + 1:], -1, 1) + 1) * 10000).astype(int)
            total += np.bincount(idx, minlength=bins)
            positives += np.bincount(idx[groups[i + 1:] == groups[i]], minlength=bins)
    assert total.sum() == len(groups) * (len(groups) - 1) // 2
    hit = positives[::-1].cumsum()
    precision = hit / np.maximum(1, total[::-1].cumsum())
    return float(precision @ positives[::-1] / positives.sum())


def recovery(groups, parts):
    assert len(groups) == len(parts)
    _, component, sizes = np.unique(parts, return_inverse=True, return_counts=True)
    _, source = np.unique(groups, return_inverse=True)
    fragments = [np.unique(component[source == g]) for g in np.unique(source)]
    counts = np.bincount(source)
    whole = np.array([len(ids) == 1 for ids in fragments])
    exact = [w and sizes[ids[0]] == n for w, ids, n in zip(whole, fragments, counts)]
    C = len(sizes)
    t = round(0.2 * C)
    def exposure(m):
        # Conditional on one detected component being assigned to test.
        if m > t:
            return 1.0
        return 1 - np.prod([(t - j) / (C - j) for j in range(1, m)])
    return dict(whole=float(whole.mean()), exact=float(np.mean(exact)),
                conditional_exposure=float(np.average([exposure(len(x)) for x in fragments], weights=counts)),
                largest=float(sizes.max() / len(parts)), components=C)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("results/gpu_recovery.json"))
    args = parser.parse_args()
    root = args.root
    source_y = np.load(root / "data/cifar_aug.npz")["y"]
    pick = np.concatenate([np.flatnonzero(source_y == c)[:50] for c in range(10)])
    summary = {}
    for name in ("cifaraug10-weak", "cifaraug10-medium", "cifaraug10-strong", "leafA", "leafB"):
        cifar = name.startswith("cifar")
        if cifar:
            groups = np.repeat(pick, 16)
        else:
            with (root / f"data/manifests/{name}.csv").open(newline="") as file:
                groups = np.array([r["group"] for r in csv.DictReader(file)])
        entry = dict(n=len(groups), sources=len(np.unique(groups)), raw_cosine={}, partitions={})
        for model in ("sscd", "dinov2_s14"):
            prefix = "cifaraug" if cifar else name
            with np.load(root / f"features/{prefix}_{model}_224.npz") as features:
                if cifar:
                    x = features[name.split("-")[1]][pick].reshape(len(groups), -1)
                else:
                    x = features["feat"]
            assert len(x) == len(groups) and np.isfinite(x).all()
            entry["raw_cosine"][model] = cosine_ap(x, groups)
            for prefix in ("sem", "all"):
                method = f"{prefix}_{model}"
                entry["partitions"][method] = {}
                for alpha in ("0.01", "0.001", "0.0001"):
                    p = np.load(root / f"results/partition_{name}_{method}_{alpha}.npy")
                    entry["partitions"][method][alpha] = recovery(groups, p)
        summary[name] = entry
        print(name, entry["raw_cosine"], flush=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()

