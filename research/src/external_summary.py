"""Compute descriptive endpoints and pointwise paired t intervals from the saved counts."""
import argparse, csv, hashlib, json, math
from statistics import mean,stdev
from pathlib import Path
from selection_summary import summarize, POLICIES

models=["sscd","dinov2_s14","clip_b32"]
def interval(values):
    assert len(values)==10
    half=2.26215716*stdev(values)/math.sqrt(len(values))
    return [mean(values),mean(values)-half,mean(values)+half]

def load(folder,name):
    return json.loads((folder/(name+".json")).read_bytes())

def report(folder):
    dataset=load(folder,'data')
    assert dataset["archive_md5"]=="f46e308c4d50d4bf32fedad2d3d62f3b"
    assert hashlib.sha256((folder/"panels.csv").read_bytes()).hexdigest()==dataset["manifest"]
    with (folder/"panels.csv").open(newline="") as f:
        source=list(csv.DictReader(f))
    assert len(source)==len(set(x["file"] for x in source))==len(set(x["decoded_sha256"] for x in source))==18000
    raw=[load(folder,"replication_"+m) for m in models]
    assert all(row["manifest"]==dataset["manifest"] and row["model"]==n and len(row["panels"])==10 for row,n in zip(raw,models))
    assert len({r["precision"] for r in raw})==1
    out={"precision":raw[0]["precision"]}
    for k in (1,5):
        data={}
        for v in ("0","20","40","60","80","100","own"):
            key=f"k{k}_{v}"
            vals=[[p[key] for p in r["panels"]] for r in raw]
            assert all(0<=x<=300 for a in vals for x in a)
            margin=[(a-b)/3 for a,b in zip(*vals[:2])]
            data[v]={"accuracy":[mean(a)/3 for a in vals],"margin":interval(margin),"raw":margin}
        d0=data["0"]["raw"]
        d1=data["100"]["raw"]
        data["swing"]=interval([b-a for a,b in zip(d0,d1)])
        data["strict_reversals"]=sum(a<0<b for a,b in zip(d0,d1))
        data["reverse_direction"]=sum(a>0>b for a,b in zip(d0,d1))
        data["ties_at_either_endpoint"]=sum(a==0 or b==0 for a,b in zip(d0,d1))
        out[f"k{k}"]=data
    ridge=load(folder,"ridge_panels")
    assert all(len(ridge[m])==10 for m in models)
    out["ridge"]={}
    for key in ("control_0.1","control_1","control_10","exposed_0.1","exposed_1","exposed_10"):
        vals=[[p[key] for p in ridge[m]] for m in models]
        assert all(0<=x<=300 for a in vals for x in a)
        out["ridge"][key]=dict(accuracy=[mean(a)/3 for a in vals],
           wins=sum(a>b for a,b in zip(*vals[:2])),ties=sum(a==b for a,b in zip(*vals[:2])))
    s=load(folder,'selection_eurosat')
    assert all(x["n"]==150 and x["train"]==1500 and set(x["test"])==set(models) and len(x["policies"])==14 for x in s)
    out["selection"]=summarize(s)
    return out

def display(out):
    print("Accuracies in model order",models)
    for k in ("k1","k5"):
        d=out[k]
        for v in ("0","100"):
            print(k,v,[round(a,2) for a in d[v]["accuracy"]],"margin and interval",[round(a,2) for a in d[v]["margin"]])
        print("Change and interval",[round(a,2) for a in d["swing"]],"strict reversals",d["strict_reversals"])
    print("Loss order",POLICIES)
    for pct in (0,50,100):
        print(pct,[round(out["selection"][pct][m]["loss"],2) for m in POLICIES])
    print("Checked 420 neighbour counts, 180 ridge scores and 420 policies for internal consistency.")

def tex(out):
    rows=[]
    for k in ("k1","k5"):
        for i,label in enumerate(["SSCD","DINOv2","CLIP"]):
            rows.append(" & ".join([label,k[1]]+[f"{out[k][str(p)]['accuracy'][i]:.2f}" for p in (0,20,40,60,80,100,"own")])+r" \\")
    return "\n".join([r"\begin{tabular}{@{}lrrrrrrrr@{}}",r"\toprule",r"Encoder & $k$ & 0 & 20 & 40 & 60 & 80 & 100 & Own \\",r"\midrule",*rows,r"\bottomrule",r"\end{tabular}"])+"\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    r=report(args.folder)
    display(r)
    if args.save:
        args.save.mkdir(exist_ok=True,parents=True)
        (args.save/"external_summary.json").write_text(json.dumps(r,indent=2)+"\n")
        (args.save/"external.tex").write_text(tex(r))

