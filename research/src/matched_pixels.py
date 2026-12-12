"""Run the pixel-only comparison on exactly the rows in a leaf manifest."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

import detector as D
import exp_detect


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--out", type=Path, default=Path("results"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    exp_detect.RES = str(args.out)
    with (args.root / "data/manifests/leafB.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    grey = []
    for row in rows:
        with Image.open(args.root / row["path"].replace("\\", "/")) as im:
            grey.append(D.gray64(im))
    labels = np.unique([r["label"] for r in rows], return_inverse=True)[1]
    groups = np.array([r["group"] for r in rows])
    variants = np.array([r["variant"] for r in rows])
    base, transformed = D.lazy_structure_views(grey)
    scorer = D.Scorer(base, transformed, H8=D.hash_views(grey)).precompute().local_scale(labels)
    metrics = exp_detect.evaluate(scorer, "leafB_variants_pix", labels, groups, variants, [0.01, 0.001, 0.0001])
    result = dict(name="leafB_variants", n=len(rows), groups=len(np.unique(groups)), methods={"pix": metrics})
    (args.out / "detect_leafB_variants_pix.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main()

