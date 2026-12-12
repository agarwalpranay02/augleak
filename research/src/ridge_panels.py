"""Linear decision rule sensitivity on the same fixed CIFAR panels as replicate.py."""
import argparse
import json
from pathlib import Path
import os

os.environ["OPENBLAS_NUM_THREADS"] = "2"
import numpy as np


def classify(train, test, y, penalty):
    # Squared loss summed over training images, with an unpenalised intercept.
    mu = train.mean(axis=0)
    targets = np.eye(10)[y]
    prior = targets.mean(axis=0)
    features = train - mu
    gram = features.T @ features
    w = np.linalg.solve(gram + penalty * np.eye(len(gram)), features.T @ (targets - prior))
    return ((test - mu) @ w + prior).argmax(axis=1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("replication"))
    folder=p.parse_args().out
    labels=np.repeat(np.arange(10),30)
    y=np.r_[np.repeat(np.arange(10),120),labels]
    results={}
    for model in ("sscd","dinov2_s14","clip_b32"):
        metadata=json.loads((folder/f"replication_{model}.json").read_bytes())
        rows=[]
        for index in range(10):
            arr=folder/f"{metadata['manifest'][:16]}_{model}_{index}.npy"
            x=np.load(arr,allow_pickle=False).astype(np.float64)
            x/=np.linalg.norm(x,axis=1,keepdims=True)
            assert len(x)==2100 and np.isfinite(x).all()
            row={}
            for name, train in [("control",x[:1500]),("exposed",np.r_[x[:1200],x[1500:1800]])]:
                for penalty in (0.1,1,10):
                    row[f"{name}_{penalty}"]=int((classify(train,x[1800:],y,penalty)==labels).sum())
            rows.append(row)
        results[model]=rows
        print(model,{k:round(sum(row[k] for row in rows)/30,2) for k in rows[0]},flush=True)
    (folder/"ridge_panels.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":
    main()
