"""Independent check on EuroSAT selection, ignoring the original scoring functions."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
from pathlib import Path
import argparse
import csv
import json
import numpy as np


def check(out):
    rows=json.loads((out/"selection_eurosat.json").read_bytes())
    with (out/"panels.csv").open(newline="") as f:
        source=list(csv.DictReader(f))
    meta=json.loads((out/"data.json").read_bytes())
    count=0
    for j in range(10):
        subset=source[j*1800:(j+1)*1800]
        y=np.array([Path(r["file"]).parent.name for r in subset])
        groups=np.array([r["decoded_sha256"] for r in subset])
        valid=np.concatenate([np.arange(1500+30*c,1515+30*c) for c in range(10)])
        test=valid+15
        truths=y[np.r_[valid,test]]
        assert len(set(groups[valid])&set(groups[test]))==0
        by_model={}
        for model in ("dinov2_s14","sscd","clip_b32"):
            features=np.load(out/f"{meta['manifest'][:16]}_{model}_{j}.npy").astype("f")
            x=features / np.linalg.norm(features,axis=-1,keepdims=True)
            by_model[model]=x[np.r_[valid,test]+300] @ x[:1800].T
        for r in rows[j*3:(j+1)*3]:
            assert r["panel"]==j and r["pct"] in (0,50,100)
            order=np.random.default_rng(76400+j).permutation(150)
            take=np.r_[np.arange(1200),test-300,np.where(order<r["pct"]*150//100,valid,valid-300)]
            assert not (set(groups[take]) & set(groups[test]))
            keep=~np.isin(groups[take],groups[valid])
            assert sum(~keep)==r['exposed']
            for model,sim in by_model.items():
                for name,idx,cols in [("none",slice(150),take),("oracle",slice(150),take[keep]),("test",slice(150,None),take)]:
                    ids=sim[idx][:,cols].argmax(axis=1)
                    got=int(sum(y[cols[ids]]==truths[idx]))
                    expected=r["test"][model] if name=="test" else r["policies"][name]["valid"][model]
                    if got!=expected:raise AssertionError((model,j,r["pct"],name,got,expected))
                    count+=1
    assert count==270
    print(f"Verified {count} selection counts against source labels. No exact source leakage into the selection test.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    check(p.parse_args().out)

