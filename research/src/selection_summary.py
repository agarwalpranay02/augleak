"""Recompute selection loss and check all removal controls using only the standard library."""
import argparse
import json
from pathlib import Path
from statistics import mean, stdev

LABELS = {"cifar":"CIFAR-10","leafA":"Ridge gourd","leafB":"Brinjal"}
POLICIES = ["none","pixels_0.001","sham_pixels_0.001","sscd_0.001","sham_sscd_0.001","oracle"]


def summarize(rows):
    assert len(rows)==30
    assert {(r["panel"],r["pct"]) for r in rows}=={(j,p) for j in range(10) for p in (0,50,100)}
    output = {}
    for pct in (0,50,100):
        runs = sorted((r for r in rows if r["pct"]==pct),key=lambda r:r["panel"])
        info = {}
        for key in runs[0]["policies"]:
            loss, hits, removed, ties = [], 0, 0, 0
            for r in runs:
                h = r["test"]
                n = r["n"]
                assert r["exposed"]==n*pct//100
                policy = r["policies"][key]
                val = policy["valid"]
                assert val.keys()==h.keys()
                assert all(0<=v<=n for v in [*val.values(),*h.values()])
                winners = [m for m in val if val[m]==max(val.values())]
                assert winners==policy["winners"]
                regret = max(h.values())-mean(h[m] for m in winners)
                assert abs(regret-policy["regret"])<1e-8
                loss.append(regret*100/n)
                ties += int(len(winners)>1)
                assert 0<=policy["hits"]<=min(policy["removed"],r["exposed"])
                if key.startswith("sham_"):
                    assert policy["removed"]==r["policies"][key[5:]]["removed"]
                if key=="oracle":
                    assert policy["removed"]==policy["hits"]==r["exposed"]
                if key=="none":
                    assert policy["removed"]==0
                hits += policy["hits"]
                removed += policy["removed"]
            info[key] = dict(loss=mean(loss),sd=stdev(loss),zero=loss.count(0),ties=ties,
                             hits=hits,removed=removed,per_panel=loss)
        output[pct] = info
    return output


def report(folder):
    return {k:summarize(json.loads((folder/f"selection_{k}.json").read_text())) for k in LABELS}


def make_tables(folder,out,table):
    data = report(folder)
    rows = []
    for k in LABELS:
        for pct in (0,50,100):
            r = data[k][pct]
            rows.append([LABELS[k],str(pct)]+[f"{r[m]['loss']:.2f}" for m in POLICIES])
    table(out,"selection",["Dataset",r"Exp. (\%)","None","Pixel","Rand. P","SSCD","Rand. S","Oracle"],rows)
    rows = []
    for k in LABELS:
        for m in ("pixels","sscd"):
            vals = data[k][100]
            entries = [vals[f"{m}_{a}"] for a in (0.0001,0.001,0.01)]
            v = entries[1]
            rows.append([LABELS[k],"Pixel" if m=="pixels" else "SSCD",v["hits"],v["removed"]-v["hits"],
                         v["zero"],v["ties"],*[f"{x['loss']:.2f}" for x in entries]])
    table(out,"selection_sweep",["Dataset","Audit","TP","FP","Zero","Ties",r"$10^{-4}$",r"$10^{-3}$",r"$10^{-2}$"],rows)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path,nargs="?",default=Path(__file__).resolve().parents[1]/"results")
    print(json.dumps(report(ap.parse_args().folder),indent=2))

