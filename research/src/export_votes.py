"""Export per-query class predictions for independent analysis. No raw photographs."""
from pathlib import Path
import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
import argparse, json, csv
import numpy as np

MODELS=["sscd","dinov2_s14","clip_b32"]
LEVELS=["0","20","40","60","80","100","own"]

def export(source,path):
    payload={m:json.loads((source/f"replication_{m}.json").read_bytes()) for m in MODELS}
    labels=np.repeat(np.arange(10),30)
    y=np.r_[np.repeat(np.arange(10),120),labels]
    idx=np.arange(300)
    with path.open("w",newline="") as stream:
        out=csv.writer(stream)
        out.writerow(["panel","query","label"]+[f"{m}_k{k}_{l}" for m in MODELS for l in LEVELS for k in (1,5)])
        for j in range(10):
            cols=[np.full(300,j),idx,labels]
            for m in MODELS:
                a=np.load(source/f"{payload[m]['manifest'][:16]}_{m}_{j}.npy",allow_pickle=False).astype("f")
                a/=np.linalg.norm(a,axis=1,keepdims=True)
                sims=a[1800:]@a[:1800].T
                for l in LEVELS:
                    s=sims[:,:1500].copy()
                    if l=="own":
                        s[idx,idx+1200]=sims[idx,idx+1500]
                    else:
                        chosen=idx[idx%30<int(l)*30//100]
                        s[:,1200+chosen]=sims[:,1500+chosen]
                    # Stable tie break at the fifth score, then closest label in a tied vote.
                    rank=np.argsort(-s,axis=1,kind="stable")[:,:5]
                    votes=y[rank]
                    hist=np.eye(10,dtype=np.int16)[votes].sum(axis=1)
                    modal=hist.max(axis=1)
                    best=hist[idx[:,None],votes]==modal[:,None]
                    for k,pred in [(1,votes[:,0]),(5,votes[idx,best.argmax(axis=1)])]:
                        assert (pred==labels).sum()==payload[m]["panels"][j][f"k{k}_{l}"]
                        cols.append(pred)
            out.writerows(zip(*cols))
    print(path,"wrote 126,000 individual class decisions")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--save",type=Path,required=True)
    args=ap.parse_args()
    export(args.out,args.save)

