"""PlantDoc-Aug: a controlled pre-augmented release built from full-resolution field photographs.

Every PlantDoc training photograph becomes a source with K versions (version 0 untouched) at a
given edit strength, generated at SIZE pixels with the edit families of CIFAR-Aug (cifar_aug.py),
scaled to the image size. Fresh photographs are the official PlantDoc test images, minus every
test image that has a copy in training: byte-identical files, the copies confirmed by the author
(results/plantdoc_manual.json) and every image AugLeak flags at alpha = 1e-2
(results/audit_plantdoc.json). The release is never written to disk: versions are generated
deterministically and embedded on the fly.

    python src/plantdoc_aug.py --backbone mobilenetv3 --strength medium
writes features/plantdoc-aug_{backbone}_{strength}_{size}.npz and appends to
results/inflation_plantdoc_aug.jsonl (random split, group split, fresh; linear probe and 1-NN).
"""
import argparse, csv, hashlib, json, os, random, sys, time
import numpy as np, torch
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
sys.path.insert(0, os.path.dirname(__file__))
import backbones, leaklib
from cifar_aug import FILTERS, photometric
from extract import run

torch.set_num_threads(2)


def geometric(im, r, rot, scale, size):
    if r.random() < 0.5:
        im = ImageOps.mirror(im)
    if rot:
        im = im.rotate(r.uniform(-rot, rot), resample=Image.BILINEAR, fillcolor=(0, 0, 0))
    if scale < 1:
        s = r.uniform(scale, 1.0)
        w = int(round(size * s)); x = r.randint(0, size - w); y = r.randint(0, size - w)
        im = im.crop((x, y, x + w, y + w)).resize((size, size), Image.BILINEAR)
    return im


def augment(im, r, strength, size):
    if strength == "weak":
        im = photometric(im, r, 0.15)
        return ImageOps.mirror(im) if r.random() < 0.5 else im
    if strength == "medium":
        return photometric(geometric(im, r, 20, 0.75, size), r, 0.3)
    im = photometric(geometric(im, r, 30, 0.6, size), r, 0.4)
    for f in r.sample(FILTERS, r.randint(1, 2)):
        im = f(im, r)
    return im


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backbone", default="mobilenetv3"); ap.add_argument("--strength", default="medium")
    ap.add_argument("--k", type=int, default=8); ap.add_argument("--size", type=int, default=160)
    ap.add_argument("--embed", type=int, default=0, help="backbone input size (default: --size)")
    ap.add_argument("--seeds", default="0,1,2"); ap.add_argument("--test-frac", type=float, default=0.2)
    a = ap.parse_args()
    emb = a.embed or a.size
    rows = list(csv.DictReader(open("data/manifests/plantdoc.csv")))
    classes = sorted({r["label"] for r in rows})
    tr = [r for r in rows if r["split"] == "train"]; te = [r for r in rows if r["split"] == "test"]
    # fresh photographs: official test images without any known or detected copy in training
    aud = json.load(open("results/audit_plantdoc.json"))
    test_paths = [r["path"] for r in te]
    train_md5 = {md5(r["path"]) for r in tr}
    bad = {p for p in test_paths if md5(p) in train_md5}
    bad |= {q["test"] for q in json.load(open("results/plantdoc_manual.json"))["pairs"] if q["same_photo"]}
    bad |= {p for p, pv in zip(test_paths, aud["p_same_test"]) if pv < 1e-2}
    fresh = [r for r in te if r["path"] not in bad]
    print(f"{len(tr)} sources, {len(te)} test, {len(fresh)} fresh after removing {len(te) - len(fresh)}", flush=True)

    out = f"features/plantdoc-aug_{a.backbone}_{a.strength}_{a.size}_{emb}.npz"
    if not os.path.exists(out):
        model = backbones.load(a.backbone)
        items, src, ver = [], [], []
        for i, r in enumerate(tr):
            base = Image.open(r["path"]).convert("RGB").resize((a.size, a.size), Image.BILINEAR)
            rr = random.Random(1000003 * i + {"weak": 1, "medium": 2, "strong": 3}[a.strength])
            for v in range(a.k):
                im = base if v == 0 else augment(base, rr, a.strength, a.size)
                items.append(np.asarray(im.resize((emb, emb), Image.BILINEAR), dtype=np.uint8)); src.append(i); ver.append(v)
        t = time.time()
        F, _ = run(model, items, emb, True, False)
        fr = [np.asarray(Image.open(r["path"]).convert("RGB").resize((a.size, a.size), Image.BILINEAR).resize((emb, emb), Image.BILINEAR), dtype=np.uint8) for r in fresh]
        Ff, _ = run(model, fr, emb, True, False)
        print(f"embedded {len(items) + len(fr)} images in {time.time() - t:.0f}s", flush=True)
        np.savez(out, feat=F, src=np.array(src), ver=np.array(ver), y=np.array([classes.index(tr[s]["label"]) for s in src]),
                 fresh=Ff, fresh_y=np.array([classes.index(r["label"]) for r in fresh]))
    D = np.load(out)
    F, y, g, Ff, yf = D["feat"].astype(np.float32), D["y"], D["src"], D["fresh"].astype(np.float32), D["fresh_y"]
    with open("results/inflation_plantdoc_aug.jsonl", "a") as fo:
        for seed in map(int, a.seeds.split(",")):
            for split in ("random", "group"):
                rng = np.random.default_rng(seed)
                itr, ite = leaklib.random_split(len(y), a.test_frac, rng) if split == "random" else leaklib.group_split(g, a.test_frac, rng)
                q = float(leaklib.leaked_mask(g, itr, ite).mean())
                lp = leaklib.linear_probe(F[itr], y[itr], np.concatenate([F[ite], Ff]), seed=seed)
                nn = leaklib.knn_predict(F[itr], y[itr], np.concatenate([F[ite], Ff]))
                n = len(ite)
                rec = dict(dataset="plantdoc-aug", backbone=a.backbone, strength=a.strength, k=a.k, size=a.size, embed=emb,
                           split=split, seed=seed, q=q, n_test=int(n), n_fresh=int(len(yf)),
                           acc_lp=float((lp[:n] == y[ite]).mean()), acc_1nn=float((nn[:n] == y[ite]).mean()),
                           fresh_lp=float((lp[n:] == yf).mean()), fresh_1nn=float((nn[n:] == yf).mean()))
                print(json.dumps(rec), flush=True); fo.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
