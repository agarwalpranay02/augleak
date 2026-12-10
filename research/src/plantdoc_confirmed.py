"""Linear-probe and 1-NN accuracy on the PlantDoc test photographs the author confirmed as copies of
training photographs (plantdoc_manual.json) against the rest of the official test set, for each backbone
whose features are in features/. Usage: python src/plantdoc_confirmed.py mobilenetv3 effnet_b0 clip_b32
"""
import csv, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leaklib import linear_probe, knn_predict
R_ = list(csv.DictReader(open("data/manifests/plantdoc.csv")))
labs = sorted({r["label"] for r in R_}); y = np.array([labs.index(r["label"]) for r in R_])
sp = np.array([r["split"] for r in R_]); tr = np.where(sp == "train")[0]; te = np.where(sp == "test")[0]
k_ = {R_[i]["path"]: k for k, i in enumerate(te)}
man = json.load(open("results/plantdoc_manual.json"))["pairs"]
yes = [q for q in man if q["same_photo"]]
dup = np.zeros(len(te), bool)
for q in yes: dup[k_[q["test"]]] = True
print("confirmed copies:", int(dup.sum()), "test:", len(te))
out = {}
for bb in sys.argv[1:]:
    ff = sorted([x for x in os.listdir("features") if x.startswith(f"plantdoc_{bb}_")])
    F = np.load(f"features/{ff[0]}")["feat"].astype(np.float32)
    c = linear_probe(F[tr], y[tr], F[te]) == y[te]; cn = knn_predict(F[tr], y[tr], F[te], 1) == y[te]
    out[bb] = dict(lp_all=float(c.mean()), lp_dup=float(c[dup].mean()), lp_rest=float(c[~dup].mean()),
                   nn_all=float(cn.mean()), nn_dup=float(cn[dup].mean()), nn_rest=float(cn[~dup].mean()), n_dup=int(dup.sum()), file=ff[0])
    print(bb, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[bb].items()})
json.dump(out, open("results/plantdoc_confirmed_probes.json", "w"), indent=1)
