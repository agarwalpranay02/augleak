"""Disjoint panels for the fixed-query experiment. Run via run_replication.bat."""
import argparse
import csv
import gc
import hashlib
import json
import os
import platform
import random
import time
from pathlib import Path

import numpy as np
from PIL import Image

from cifar_aug import augment


def make_panels(root):
    with (root/"data/manifests/cifar10.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    old, new = random.Random(0), random.Random(202712)
    labels = sorted({r["label"] for r in rows})
    assert len(labels) == 10
    selected = []
    for label in labels:
        pools = []
        for split, prior, count in [("train", 200, 1500), ("test", 300, 300)]:
            paths = [r["path"] for r in rows if r["split"] == split and r["label"] == label]
            exclude = set(old.sample(paths, prior))
            pools.append(new.sample([p for p in paths if p not in exclude], count))
        selected.append(pools)
    panels = []
    for j in range(10):
        common, donor, test = [], [], []
        for train, query in selected:
            common += train[j*150:j*150+120]
            donor += train[j*150+120:(j+1)*150]
            test += query[j*30:(j+1)*30]
        panels.append(common + donor + test)
    assert len(set(sum(panels, []))) == 18000
    return panels


def load_panel(root, paths, seed):
    images = []
    for p in paths:
        with Image.open(root/p) as img:
            images.append(img.convert("RGB"))
    # A donor and the query replacing it receive identical random parameters.
    edits = [np.asarray(augment(img, random.Random(seed + (i if i < 1500 else i-300)), "medium"))
             for i, img in enumerate(images)]
    return np.stack(edits + [np.asarray(img) for img in images[-300:]])


def score(x):
    x = x.astype(np.float32)
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    assert np.isfinite(norm).all() and norm.min() > 0
    x /= norm
    sim = x[1800:] @ x[:1800].T
    labels = np.r_[np.repeat(np.arange(10), 120), np.repeat(np.arange(10), 30)]
    gold = labels[-300:]
    ridx = np.arange(300)
    # Replace only the query's own matched donor, leaving 1,499 other images fixed.
    alone = sim[:, :1500].copy()
    alone[ridx, 1200+ridx] = sim[ridx, 1500+ridx]
    correct = {}
    for f in (0, 20, 40, 60, 80, 100, "own"):
        if f == "own":
            scores = alone
        else:
            replace = ridx % 30 < f * 30 // 100
            scores = sim[:, :1500].copy()
            scores[:, 1200+ridx[replace]] = sim[:, 1500+ridx[replace]]
        top = np.argsort(-scores, axis=1, kind="stable")[:, :5]
        for k in (1, 5):
            # Break tied plurality votes by the closest tied neighbour.
            votes = labels[top[:, :k]]
            counts = (votes[:, :, None] == votes[:, None, :]).sum(axis=2)
            hit = votes[ridx, counts.argmax(axis=1)] == gold
            correct[f"k{k}_{f}"] = int(hit.sum())
    assert all(0 <= n <= 300 for n in correct.values())
    return correct


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("replication"))
    ap.add_argument("--models", nargs="+", default=["sscd", "dinov2_s14", "clip_b32"])
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--dino-repo", type=Path, default=Path.home()/".cache/torch/hub/facebookresearch_dinov2_main")
    args = ap.parse_args()
    root = args.root.resolve()
    os.environ["AUGLEAK_WEIGHTS"] = str(root/"weights")
    import torch
    import backbones
    from extract import run
    panels = make_panels(root)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = hashlib.sha256(json.dumps(panels).encode()).hexdigest()
    for model in args.models:
        start = time.monotonic()
        if model == "dinov2_s14" and args.dino_repo.is_dir():
            net = torch.hub.load(str(args.dino_repo), "dinov2_vits14", source="local")
            tower = backbones.Wrapped(net, backbones.IMAGENET_MEAN, backbones.IMAGENET_STD).eval()
            del net
        else:
            tower = backbones.load(model)
        results = []
        for j, paths in enumerate(panels):
            cache = args.out/f"{manifest[:16]}_{model}_{j}.npy"
            if not cache.exists():
                images = load_panel(root, paths, 9000000+j*2000)
                feat, _ = run(tower, images, 224, True, False, bs=args.batch)
                np.save(cache.with_suffix(".tmp.npy"), feat)
                cache.with_suffix(".tmp.npy").replace(cache)
            x = np.load(cache, allow_pickle=False)
            assert len(x) == 2100
            row = score(x)
            results.append(row)
            print(model, j+1, row["k1_0"], row["k1_100"], flush=True)
        payload = dict(model=model, manifest=manifest, panels=results, seconds=time.monotonic()-start,
                       device=torch.cuda.get_device_name() if torch.cuda.is_available() else "cpu",
                       python=platform.python_version(), torch=torch.__version__, numpy=np.__version__,
                       batch=args.batch)
        (args.out/f"replication_{model}.json").write_text(json.dumps(payload, indent=2)+"\n")
        del tower
        gc.collect()
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
