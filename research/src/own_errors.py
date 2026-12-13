"""Exploratory matched-error diagnostic for CIFAR and EuroSAT. Requires the original feature caches."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
import argparse
from pathlib import Path
import json
import numpy as np


def diagnostic(folder):
    result=[]
    names=["sscd","dinov2_s14"]
    labels=np.repeat(np.arange(10),30)
    gallery=np.r_[np.repeat(np.arange(10),120),labels]
    logs={m:json.loads((folder/f"replication_{m}.json").read_bytes()) for m in names}
    assert len({x["manifest"] for x in logs.values()})==1
    for j in range(10):
        masks={}
        for m in names:
            src=logs[m]
            a=np.load(folder/f"{src['manifest'][:16]}_{m}_{j}.npy").astype("f")
            a/=np.linalg.norm(a,axis=1,keepdims=True)
            sim=a[1800:]@a[:1800].T
            test=sim[:,:1500].copy()
            r=np.arange(300)
            control=gallery[test.argmax(axis=1)]==labels
            test[r,r+1200]=sim[r,r+1500]
            own=gallery[test.argmax(axis=1)]==labels
            assert control.sum()==src["panels"][j]["k1_0"]
            assert own.sum()==src["panels"][j]["k1_own"]
            masks[m]=(control,own)
        common=~masks[names[0]][0]&~masks[names[1]][0]
        row=dict(panel=j,common_errors=int(common.sum()))
        for m,(base,own) in masks.items():
            row[m]=dict(base_correct=int(base.sum()),fixed=int((~base&own).sum()),
                        lost=int((base&~own).sum()),common_fixed=int((common&own).sum()))
        result.append(row)
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True,help="Directory containing panel features and counts")
    ap.add_argument("--save",type=Path,required=True,help="JSON output file")
    args=ap.parse_args()
    rows=diagnostic(args.out)
    args.save.write_text(json.dumps(rows,indent=1)+"\n")
    print("Common mistakes",sum(a["common_errors"] for a in rows))
    for m in ("sscd","dinov2_s14"):
        print(m,{k:sum(a[m][k] for a in rows) for k in rows[0][m]})
