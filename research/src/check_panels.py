"""Verify path and decoded-pixel separation and independently score the cached panel features."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image
from replicate import make_panels


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--out", type=Path, default=Path("replication"))
    args = p.parse_args()
    panels = make_panels(args.root)
    manifest = hashlib.sha256(json.dumps(panels).encode()).hexdigest()
    data = np.load(args.root/"data/cifar_aug.npz")
    def digest(x):
        return hashlib.sha256(x.tobytes()).digest()
    earlier = {digest(x) for x in data["weak"][:,0]} | {digest(x) for x in data["fresh"]}
    hashes = []
    cross = 0
    for panel in panels:
        current = []
        for path in panel:
            with Image.open(args.root/path) as img:
                current.append(digest(img.convert("RGB")))
        cross += len(set(current[:1500]) & set(current[1500:]))
        hashes += current
    summary = dict(manifest=manifest, unique_sources=len(set(hashes)), files=len(hashes),
                   decoded_overlap_prior=len(set(hashes) & earlier), within_panel_cross=cross)
    print(summary,flush=True)
    labels = np.repeat(np.arange(10),30)
    gallery = np.r_[np.repeat(np.arange(10),120),labels]
    comparisons = 0
    for model in ["sscd", "dinov2_s14", "clip_b32"]:
        payload=json.loads((args.out/f"replication_{model}.json").read_bytes())
        assert payload["manifest"] == manifest
        for j, row in enumerate(payload["panels"]):
            x = np.load(args.out/f"{manifest[:16]}_{model}_{j}.npy").astype(np.float32)
            x /= np.linalg.norm(x,axis=1,keepdims=True)
            sim=x[-300:] @ x[:1800].T
            for level in (0,20,40,60,80,100,"own"):
                count=[0,0]
                for i,score in enumerate(sim):
                    scores=score[:1500].copy()
                    if level=="own":
                        scores[1200+i]=score[1500+i]
                    else:
                        m=level*30//100
                        scores[1200:].reshape(10,30)[:,:m]=score[1500:].reshape(10,30)[:,:m]
                    top=np.argpartition(-scores,4)[:5]
                    if (scores>=scores[top].min()).sum()>5:
                        top=np.argsort(-scores,kind="stable")[:5]
                    votes=gallery[sorted(top,key=lambda k:(-scores[k],k))]
                    count[0]+=int(votes[0]==labels[i])
                    count[1]+=int(Counter(votes).most_common(1)[0][0]==labels[i])
                assert count==[row[f"k1_{level}"],row[f"k5_{level}"]],(model,j,level)
                comparisons+=2
    summary["checked_counts"]=comparisons
    (args.out/"panel_checks.json").write_text(json.dumps(summary,indent=2)+"\n")
    print("Checked",comparisons,"panel counts")


if __name__=="__main__":
    main()
