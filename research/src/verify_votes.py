"""Check all released per-query predictions and compute the common-error diagnostic using the standard library."""
import argparse, csv, json
from pathlib import Path
from statistics import mean, stdev


def check(base,records):
    with (base/f"predictions_{records}.csv").open(newline="") as f:
        data=list(csv.DictReader(f))
    assert len(data)==3000
    assert all((int(x["panel"]),int(x["query"]),int(x["label"]))==(i//300,i%300,(i%300)//30) for i,x in enumerate(data))
    assert all(0<=int(x[k])<10 for x in data for k in x if k not in ['panel','query'])
    models=["sscd","dinov2_s14","clip_b32"]
    for m in models:
        payload=json.loads((base/f"replication_{m}.json").read_bytes())
        for j,r in enumerate(payload["panels"]):
            block=data[300*j:300*(j+1)]
            for k,v in r.items():
                assert sum(x[m+"_"+k]==x["label"] for x in block)==v
    rows=json.loads((base/f"own_{records}.json").read_bytes())
    errors=[]
    for j in range(10):
        block=data[j*300:(j+1)*300]
        common=[x for x in block if all(x[m+"_k1_0"]!=x["label"] for m in models[:2])]
        assert len(common)==rows[j]["common_errors"]
        for m in models[:2]:
            control=lambda x:x[m+"_k1_0"]==x["label"]
            own=lambda x:x[m+"_k1_own"]==x["label"]
            assert rows[j][m]==dict(base_correct=sum(map(control,block)),
                fixed=sum(not control(x) and own(x) for x in block),
                lost=sum(control(x) and not own(x) for x in block),common_fixed=sum(map(own,common)))
        errors.extend(common)
    print(records,"126,000 class decisions checked against 420 panel counts")
    print("Joint errors",len(errors))
    for m in models[:2]:
        fixes=sum(x[m+"_k1_own"]==x["label"] for x in errors)
        print(m,"fixed",fixes,"of",len(errors))
    return rows

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path)
    ap.add_argument("dataset",choices=["cifar","eurosat"])
    args=ap.parse_args()
    check(args.folder,args.dataset)

