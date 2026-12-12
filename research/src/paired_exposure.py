"""Change training exposure while holding each test photograph and class count fixed."""
import argparse
import json
from pathlib import Path

import numpy as np


def balanced_splits(y, seed):
    rng = np.random.default_rng(seed)
    per_class = [rng.permutation(np.flatnonzero(y == c)) for c in np.unique(y)]
    folds = np.stack(per_class).reshape(10, 5, 40).transpose(1, 0, 2).reshape(5, 400)
    for i in range(5):
        test, donor = folds[i], folds[(i + 1) % 5]
        common = np.concatenate([folds[(i + j) % 5] for j in (2, 3, 4)])
        assert len(np.unique(np.concatenate([test, donor, common]))) == len(y)
        assert np.array_equal(y[test], y[donor])
        yield test, donor, common


def evaluate(features, labels):
    x = features.astype(np.float32)
    x /= np.maximum(np.linalg.norm(x, axis=2, keepdims=True), 1e-12)
    runs = []
    for seed in range(10):
        rng = np.random.default_rng(3000 + seed)
        success = np.zeros((2, len(labels)), dtype=bool)
        for test, donor, common in balanced_splits(labels, seed):
            versions = rng.integers(1, 16, len(test))
            shared = x[common, rng.integers(1, 16, len(common))]
            for index, extra in enumerate((donor, test)):
                train = np.concatenate([shared, x[extra, versions]])
                targets = np.concatenate([labels[common], labels[extra]])
                pred = targets[(x[test, 0] @ train.T).argmax(axis=1)]
                success[index, test] = pred == labels[test]
        clean, exposed = success
        runs.append(dict(seed=seed, clean=float(clean.mean()), exposed=float(exposed.mean()),
                         gained=int((exposed & ~clean).sum()), lost=int((clean & ~exposed).sum())))
    return runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--out", type=Path, default=Path("results/paired_exposure.json"))
    args = p.parse_args()
    labels = np.load(args.root / "data/cifar_aug.npz")["y"]
    results = {}
    for model in ("sscd", "dinov2_s14"):
        with np.load(args.root / f"features/cifaraug_{model}_224.npz") as f:
            for level in ("weak", "medium", "strong"):
                rows = evaluate(f[level], labels)
                results[f"{model}/{level}"] = rows
                print(model, level, np.mean([r["clean"] for r in rows]),
                      np.mean([r["exposed"] for r in rows]), flush=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()

