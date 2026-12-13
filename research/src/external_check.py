"""Verify path and decoded-pixel separation and independently score the cached panel features."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

import numpy as np




def main():
    p = argparse.ArgumentParser(description=__doc__)

    p.add_argument("--out", type=Path, default=Path("replication"))
    args = p.parse_args()
    import csv
    f=args.out/"panels.csv"
    manifest = hashlib.sha256(f.read_bytes()).hexdigest()
    data=json.loads((args.out/"data.json").read_bytes())
    assert manifest==data["manifest"]
    rows=list(csv.DictReader(f.open(newline="")))
    assert len(rows)==len({r["file"] for r in rows})==len({r["decoded_sha256"] for r in rows})==18000
    for i,r in enumerate(rows):
        j,slot=divmod(i,1800)
        index=slot if slot<1500 else slot-300
        assert (int(r['panel']),int(r['slot']),int(r['seed']))==(j,slot,9000000+2000*j+index)
        label=slot//120 if slot<1200 else ((slot-1200)%300)//30
        assert Path(r['file']).parent.name==data["labels"][label]
    summary=dict(manifest=manifest,files=18000,unique_sources=18000)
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
