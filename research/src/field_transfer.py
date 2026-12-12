"""Fixed raw brinjal queries, one random variant per gallery source, five source folds."""
import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np
import torch


def evaluate(q, g, groups, ids, labels):
    def norm(x):
        x = x.astype(np.float32)
        return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    by_id = np.stack([np.flatnonzero(groups == i) for i in ids])
    assert by_id.shape == (850, 15)
    sim = norm(q) @ norm(g).T
    runs = []
    for seed in range(10):
        rng = np.random.default_rng(seed+4100)
        shuffled = [rng.permutation(np.flatnonzero(labels == c)) for c in np.unique(labels)]
        # Five folds with matched counts. Each class size must be divisible by five.
        folds = [np.concatenate([arr[i::5] for arr in shuffled]) for i in range(5)]
        assert all(len(fold) == 170 for fold in folds)
        variants = by_id[np.arange(len(q)), rng.integers(15, size=len(q))]
        row = {k:0 for k in ("k1_0","k1_100","k5_0","k5_100")}
        for i, test in enumerate(folds):
            donor = folds[(i+1)%5]
            assert np.array_equal(labels[test], labels[donor])
            common = np.concatenate([folds[(i+j)%5] for j in (2,3,4)])
            for frac, extra in [(0, donor), (100, test)]:
                train = np.r_[common, extra]
                scores = sim[np.ix_(test, variants[train])]
                nearest = train[np.argsort(-scores, axis=1, kind="stable")[:, :5]]
                for k in (1, 5):
                    votes = labels[nearest[:, :k]]
                    n = (votes[:, :, None] == votes[:, None, :]).sum(axis=2)
                    row[f"k{k}_{frac}"] += int((votes[np.arange(len(test)), n.argmax(axis=1)] == labels[test]).sum())
        runs.append(row)
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("replication"))
    args = parser.parse_args()
    root = args.root.resolve()
    os.environ["AUGLEAK_WEIGHTS"] = str(root/"weights")
    import backbones
    from extract import run
    paths = sorted((root/"Raw").rglob("*_Original.jpg"))
    ids = np.array([f"{p.parent.name}/{p.stem.split('_')[-2]}" for p in paths])
    labels = np.array([p.parent.name for p in paths])
    assert len(set(ids)) == len(paths) == 850
    with (root/"data/manifests/leafB.csv").open(newline="") as f:
        groups = np.array([r["group"] for r in csv.DictReader(f)])
    args.out.mkdir(parents=True,exist_ok=True)
    result = {}
    for name in ("sscd", "dinov2_s14"):
        local = Path.home()/".cache/torch/hub/facebookresearch_dinov2_main"
        if name == "dinov2_s14" and local.is_dir():
            model = torch.hub.load(str(local),"dinov2_vits14",source="local")
            tower = backbones.Wrapped(model,backbones.IMAGENET_MEAN,backbones.IMAGENET_STD).eval()
        else:
            tower = backbones.load(name)
        q,_ = run(tower, paths, 224, False, False, bs=32)
        g = np.load(root/f"features/leafB_{name}_224.npz")["feat"]
        result[name] = evaluate(q, g, groups, ids, labels)
        print(name, result[name][0], flush=True)
        del tower
    (args.out/"field_transfer.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()
