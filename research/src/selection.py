"""Exploratory audit of validation-time model choice. No fitting on test labels."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from replicate import make_panels, load_panel
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import augleak_cli as audit


def unit(x):
    x = x.astype(np.float32)
    sizes = np.linalg.norm(x, axis=1, keepdims=True)
    assert np.isfinite(x).all() and sizes.min() > 0
    return x / sizes


def cifar(root, cache):
    panels = make_panels(root)
    key = hashlib.sha256(json.dumps(panels).encode()).hexdigest()[:16]
    for j, paths in enumerate(panels):
        images = load_panel(root, paths, 9000000 + j*2000)
        features = {m: unit(np.load(cache/f"{key}_{m}_{j}.npy")) for m in
                    ("sscd", "dinov2_s14", "clip_b32")}
        labels = np.r_[np.repeat(np.arange(10),120),np.tile(np.repeat(np.arange(10),30),3)]
        valid = np.where(np.arange(300)%30 < 15)[0]
        test = np.setdiff1d(np.arange(300), valid)
        base = np.r_[np.arange(1200),1200+test]
        yield (features, labels, lambda i: audit.D.gray64(Image.fromarray(images[i])),
               base, 1200+valid, 1500+valid, 1800+valid, 1800+test)


def leaves(root, name):
    with (root/f"data/manifests/{name}.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    group, inverse = np.unique([r["group"] for r in rows],return_inverse=True)
    variants = np.stack([np.where(inverse==i)[0] for i in range(len(group))])
    assert variants.shape == (600 if name=="leafA" else 850,15)
    labels = np.unique([r["label"] for r in rows],return_inverse=True)[1]
    y = labels[variants[:,0]]
    assert (labels[variants]==y[:,None]).all()
    features = {m:unit(np.load(root/f"features/{name}_{m}_224.npz")["feat"])
                for m in ("sscd","dinov2_s14")}
    def gray(i):
        with Image.open(root/rows[i]["path"].replace(chr(92),"/")) as image:
            return audit.D.gray64(image.convert("RGB"))
    for j in range(10):
        rng = np.random.default_rng(90100+j)
        classes = [rng.permutation(np.where(y==c)[0]) for c in np.unique(y)]
        folds = [np.concatenate([a[k::5] for a in classes]) for k in range(5)]
        v,t,d,a,b = folds
        assert np.array_equal(y[v],y[d]) and len(t)==len(v)
        draw = np.stack([rng.permutation(r)[:2] for r in variants])
        yield (features,labels,gray,draw[np.r_[a,b],0],draw[d,0],draw[v,1],draw[v,0],draw[t,0])


def measure(panel, j):
    feats, y, gray, base, donors, siblings, valid, test = panel
    n = len(valid)
    assert np.array_equal(y[donors],y[siblings]) and np.array_equal(y[valid],y[siblings])
    bank = np.r_[base,donors,siblings]
    assert len(np.unique(np.r_[bank,valid,test])) == len(bank)+n+len(test)
    queries = np.r_[valid,test]
    sim = {m:x[queries] @ x[bank].T for m,x in feats.items()}
    pixels = audit.scores([gray(i) for i in valid],[gray(i) for i in bank])
    records = []
    for pct in (0,50,100):
        rng = np.random.default_rng(76400+j)
        exposed = rng.permutation(n) < n*pct//100
        take = np.r_[np.arange(len(base)), len(base)+np.arange(n)+n*exposed]
        train = bank[take]
        oracle = np.r_[np.zeros(len(base),bool),exposed]
        probs = {}
        for name, views in (("pixels",{k:v[:,take] for k,v in pixels.items()}),
                            ("sscd",{"cos":torch.from_numpy(sim["sscd"][:n,take].copy())})):
            p = audit.pvalues(views,y[valid],y[train],False).numpy()
            probs[name] = np.where(y[valid,None]==y[train],p,1.).min(axis=0)
        masks = {"none":np.zeros_like(oracle),"oracle":oracle}
        for m,p in probs.items():
            for alpha in (0.0001,0.001,0.01):
                mask = p < alpha
                masks[f"{m}_{alpha}"] = mask
                sham = np.zeros_like(mask)
                for c in np.unique(y[train]):
                    idx = np.where(y[train]==c)[0]
                    sham[idx] = rng.permutation(mask[idx])
                masks[f"sham_{m}_{alpha}"] = sham
        # Freeze the deployment gallery across policies. Only validation uses masking.
        def counts(s,idx,truth,excluded):
            score = s[idx][:,take].copy()
            score[:,excluded] = -np.inf
            assert (~excluded).sum()>0
            return int((y[train[score.argmax(axis=1)]] == truth).sum())
        held = {m:counts(s,slice(n,None),y[test],masks["none"]) for m,s in sim.items()}
        policies = {}
        for name,mask in masks.items():
            scores = {m:counts(s,slice(n),y[valid],mask) for m,s in sim.items()}
            # Expected loss under uniform tie breaking.
            winners = [m for m in scores if scores[m]==max(scores.values())]
            regret = max(held.values())-sum(held[m] for m in winners)/len(winners)
            policies[name] = dict(valid=scores,removed=int(mask.sum()),hits=int((mask&oracle).sum()),
                                  winners=winners,regret=regret)
        records.append(dict(panel=j,pct=pct,n=n,train=len(train),exposed=int(exposed.sum()),
                            test=held,policies=policies))
    return records


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True,help="Replication cache and output folder")
    args = ap.parse_args()
    torch.set_num_threads(4)
    for name in ("cifar","leafA","leafB"):
        panels = cifar(args.root,args.out) if name=="cifar" else leaves(args.root,name)
        rows = []
        for j,panel in enumerate(panels):
            rows.extend(measure(panel,j))
            print(name,j,rows[-1]["test"],rows[-1]["policies"]["none"]["winners"],flush=True)
        (args.out/f"selection_{name}.json").write_text(json.dumps(rows,indent=1)+"\n")


if __name__=="__main__":
    main()
