"""Numbers and the table for the foundation-model check (frozen CLIP ViT-B/32, LAION-400M).

Writes <paper>/numbers_fm.tex and <paper>/tables/foundation.tex from results/ (nothing typed by hand).
Compares the CLIP image tower with the paper's MobileNetV3 on the same splits and seeds.
"""
import json, os
import numpy as np

RES = "results"
P = os.environ.get("AUGLEAK_OUT", "output")
M = {}


def jl(f):
    return [json.loads(l) for l in open(f)] if os.path.exists(f) else []


def mean(rows, key, **kw):
    v = [r[key] for r in rows if all(r.get(k) == w for k, w in kw.items()) and r.get(key) is not None]
    return float(np.mean(v)) if v else float("nan"), (float(np.std(v, ddof=1)) if len(v) > 1 else 0.0), len(v)


pct = lambda x, d=0: f"{100 * x:.{d}f}\\%"
BB = (("mobilenetv3", "MobileNetV3-L (ImageNet)"), ("clip_b32", "CLIP ViT-B/32 (LAION-400M)"))
rows = []   # (dataset, setting, backbone, probe, reported, reference, gap)

# ---------------- CIFAR-Aug, k = 16, 2,000 sources: reported (random split) vs fresh photographs
for bb, bname in BB:
    C = jl(f"{RES}/inflation_cifar_{bb}.jsonl")
    if not C:
        continue
    for st, St in (("weak", "Weak"), ("medium", "Med"), ("strong", "Strong")):
        for pr, Pr in (("linear", "Lp"), ("knn1", "Knn")):
            rep = mean(C, "acc_random", strength=st, probe=pr, n_src=2000, k=16)
            fr = mean(C, "fresh_random_model", strength=st, probe=pr, n_src=2000, k=16)
            grp = mean(C, "acc_group", strength=st, probe=pr, n_src=2000, k=16)
            tag = "FM" if bb == "clip_b32" else "MN"
            M[f"num{tag}{St}{Pr}Rep"] = pct(rep[0]); M[f"num{tag}{St}{Pr}Fresh"] = pct(fr[0])
            M[f"num{tag}{St}{Pr}Gap"] = f"{100 * (rep[0] - fr[0]):+.0f}".replace("-", "$-$")
            M[f"num{tag}{St}{Pr}GapAbs"] = f"{abs(100 * (rep[0] - fr[0])):.0f}"
            rows.append(("CIFAR-Aug", f"{st} edits, $k{{=}}16$", bb, pr, rep, fr, grp, rep[2]))
    if bb == "clip_b32":
        gaps = [100 * (mean(C, "acc_random", strength=st, probe=pr, n_src=2000, k=16)[0] -
                       mean(C, "fresh_random_model", strength=st, probe=pr, n_src=2000, k=16)[0])
                for st in ("weak", "medium", "strong") for pr in ("linear", "knn1")]
        M["numFMgapMax"] = f"{max(gaps):.0f}"; M["numFMgapMin"] = f"{min(gaps):.0f}".replace("-", "$-$")
        M["numFMseeds"] = str(len({r["seed"] for r in C}))

# ---------------- COVID-CXR: image-level vs patient-level split
cov = json.load(open(f"{RES}/audit_covidcxr.json")) if os.path.exists(f"{RES}/audit_covidcxr.json") else {}
for bb, bname in BB + (("effnet_b0", "EfficientNet-B0"),):
    S = cov.get("splits_by_backbone", {}).get(bb)
    if not S:
        continue
    S = S["splits"]
    for pr, key in (("linear", "acc_lp"), ("knn1", "acc_1nn")):
        a = [x[key] for x in S if x["split"] == "image-level"]; b = [x[key] for x in S if x["split"] == "patient-level"]
        rows.append(("COVID-CXR", "image vs patient split", bb, pr, (np.mean(a), np.std(a, ddof=1), len(a)),
                     (np.mean(b), np.std(b, ddof=1), len(b)), None, len(a)))
        if bb == "clip_b32":
            M[f"numFMCovid{'Lp' if pr == 'linear' else 'Knn'}Gap"] = f"{100 * (np.mean(a) - np.mean(b)):.1f}"

# ---------------- official splits: flagged vs clean test images (structure-view flags at alpha = 1e-2)
for name, tag in (("braintumor", "BT"),):
    f = f"{RES}/audit_{name}.json"
    if not os.path.exists(f):
        continue
    A = json.load(open(f)); nfl = A["flags"]["0.01"]["n_flagged"]
    for bb, bname in BB:
        pr_ = A.get("probes", {}).get(bb)
        if not pr_:
            continue
        r = pr_["0.01"]
        for pr, k1, k2 in (("linear", "acc_lp_flagged", "acc_lp_clean"), ("knn1", "acc_1nn_flagged", "acc_1nn_clean")):
            rows.append(({"braintumor": "Brain MRI", "plantdoc": "PlantDoc"}[name], f"official split, {nfl} flagged", bb, pr,
                         (r[k1], 0, 1), (r[k2], 0, 1), None, 1))
        if bb == "clip_b32":
            M[f"numFM{tag}accFlag"] = pct(r["acc_lp_flagged"]); M[f"numFM{tag}accClean"] = pct(r["acc_lp_clean"])
            M[f"numFM{tag}accAll"] = pct(pr_["acc_lp_all"])
            M[f"numFM{tag}nnFlag"] = pct(r["acc_1nn_flagged"]); M[f"numFM{tag}nnClean"] = pct(r["acc_1nn_clean"])

# ---------------- PlantDoc: test photographs confirmed (by inspection) to also be in training, vs the rest
import csv, sys
sys.path.insert(0, os.path.dirname(__file__))
from leaklib import linear_probe, knn_predict
man = f"{RES}/plantdoc_manual.json"
if os.path.exists(man):
    yes = [q for q in json.load(open(man))["pairs"] if q["same_photo"]]
    R_ = list(csv.DictReader(open("data/manifests/plantdoc.csv")))
    labs = sorted({r["label"] for r in R_}); y = np.array([labs.index(r["label"]) for r in R_])
    sp = np.array([r["split"] for r in R_]); tr = np.where(sp == "train")[0]; te = np.where(sp == "test")[0]
    k_ = {R_[i]["path"]: k for k, i in enumerate(te)}; dup = np.zeros(len(te), bool)
    for q in yes: dup[k_[q["test"]]] = True
    for bb, bname in BB:
        ff = sorted([x for x in os.listdir("features") if x.startswith(f"plantdoc_{bb}_")])
        if not ff:
            continue
        F = np.load(f"features/{ff[0]}")["feat"].astype(np.float32)
        c = linear_probe(F[tr], y[tr], F[te]) == y[te]; cn = knn_predict(F[tr], y[tr], F[te], 1) == y[te]
        rows.append(("PlantDoc", f"official split, {int(dup.sum())} confirmed copies", bb, "linear", (c[dup].mean(), 0, 1), (c[~dup].mean(), 0, 1), None, 1))
        rows.append(("PlantDoc", f"official split, {int(dup.sum())} confirmed copies", bb, "knn1", (cn[dup].mean(), 0, 1), (cn[~dup].mean(), 0, 1), None, 1))
        if bb == "clip_b32":
            M["numFMPDaccDup"] = pct(c[dup].mean()); M["numFMPDaccRest"] = pct(c[~dup].mean())

# ---------------- detection on CIFAR-Aug (10 classes): CLIP embedding as the semantic view
for st, St in (("weak", "Weak"), ("medium", "Med"), ("strong", "Strong")):
    f = f"{RES}/detect_cifaraug10-{st}.json"
    if not os.path.exists(f):
        continue
    ms = json.load(open(f))["methods"]
    for key, tag in (("inv_clip_b32", "Clip"), ("all_clip_b32", "PixClip"), ("sem", "Imnet"), ("inv", "Inv"), ("pix", "Pix"), ("all", "PixInv")):
        if key in ms:
            M[f"numDet{St}{tag}AP"] = f"{ms[key]['AP']:.2f}"
            pt = ms[key]["parts"].get("0.001")
            if pt:
                M[f"numDet{St}{tag}FL"] = pct(pt["img_false_link"], 1)
                M[f"numDet{St}{tag}Hit"] = pct(pt["img_sibling_link"])

# ---------------- second judge: blind re-judgement of the inspected pairs, mixed with lower-ranked controls
kf, af = f"{RES}/second_judge_key.json", f"{RES}/second_judge_answers.json"
if os.path.exists(kf) and os.path.exists(af):
    key = json.load(open(kf)); ans = json.load(open(af))["answers"]
    first = {}
    for ds, f, fld, ka, kb in (("plantdoc", "plantdoc_manual.json", "same_photo", "test", "train"),
                               ("braintumor", "braintumor_manual.json", "near_duplicate", "test", "train"),
                               ("cifar10", "cifar10_manual.json", "near_duplicate", "test", "train"),
                               ("covid", "covid_manual.json", "same_radiograph", "a", "b")):
        for q in json.load(open(f"{RES}/{f}"))["pairs"]:
            first[(ds,) + tuple(sorted((q[ka], q[kb])))] = q[fld]
    top = [(first[(it["ds"],) + tuple(sorted((it["a"], it["b"])))], ans.get(it["id"])) for it in key if it["kind"] == "top"]
    dec = [(f, a == "same") for f, a in top if a in ("same", "different")]
    agree = np.mean([f == a for f, a in dec]); pf = np.mean([f for f, _ in dec]); pa = np.mean([a for _, a in dec])
    pe = pf * pa + (1 - pf) * (1 - pa); kappa = (agree - pe) / (1 - pe)
    yes_first = [a for f, a in dec if f]
    M.update(numSJpairs=str(len(top)), numSJdecided=str(len(dec)), numSJunsure=str(len(top) - len(dec)),
             numSJagree=pct(agree, 1), numSJkappa=f"{kappa:.2f}", numSJyesConfirmed=f"{sum(yes_first)}/{len(yes_first)}",
             numSJcontrols=str(sum(it["kind"] == "control" for it in key)))
    json.dump(dict(pairs=len(top), decided=len(dec), agreement=agree, kappa=kappa), open(f"{RES}/second_judge_summary.json", "w"), indent=1)

# ---------------- table
os.makedirs(f"{P}/tables", exist_ok=True)
with open(f"{P}/tables/foundation.tex", "w") as fo:
    fo.write("\\begin{table}[t]\n\\centering\\small\n")
    fo.write("\\caption{\\textbf{A foundation model does not remove the problem.} Frozen MobileNetV3-L (ImageNet) against a frozen "
             "CLIP ViT-B/32 image tower trained on LAION-400M, with the same heads, splits and seeds. \\emph{Reported}: random split "
             "(CIFAR-Aug), image-level split (COVID-CXR), or official-split test images that AugLeak flags as copies of training "
             "images ($\\alpha=10^{-2}$; brain MRI) or that we confirmed by inspection (PlantDoc). \\emph{Reference}: the same model on fresh CIFAR-10 photographs, a patient-level split, "
             "or the remaining test images. Accuracy in \\%; mean over seeds (3 for CIFAR-Aug, 10 for COVID-CXR).}\n\\label{tab:foundation}\n")
    fo.write("\\begin{tabular}{@{}ll l rr rr@{}}\n\\toprule\n& & & \\multicolumn{2}{c}{linear probe} & \\multicolumn{2}{c}{1-NN} \\\\\n"
             "\\cmidrule(lr){4-5}\\cmidrule(l){6-7}\n release & setting & backbone & reported & reference & reported & reference \\\\\n\\midrule\n")
    order = []
    strength_rank = {"weak": 0, "medium": 1, "strong": 2}
    rows.sort(key=lambda r: (["CIFAR-Aug", "COVID-CXR", "Brain MRI", "PlantDoc"].index(r[0]),
                             strength_rank.get(r[1].split()[0], 0), ["mobilenetv3", "effnet_b0", "clip_b32"].index(r[2])))
    for r in rows:
        k = (r[0], r[1], r[2])
        if k not in order:
            order.append(k)
    last = None
    bshort = {"mobilenetv3": "MobileNetV3-L", "clip_b32": "CLIP ViT-B/32", "effnet_b0": "EfficientNet-B0"}
    for k in order:
        if k[2] == "effnet_b0":
            continue
        cells = {}
        for r in rows:
            if (r[0], r[1], r[2]) == k:
                cells[r[3]] = (r[4][0], r[5][0])
        if last is not None and last != k[0]:
            fo.write("\\midrule\n")
        rel = k[0] if (last != k[0] or True) else ""
        f_ = lambda x: f"{100 * x:.1f}"
        fo.write(f"{k[0]} & {k[1]} & {bshort[k[2]]} & {f_(cells['linear'][0])} & {f_(cells['linear'][1])} & "
                 f"{f_(cells['knn1'][0])} & {f_(cells['knn1'][1])} \\\\\n")
        last = k[0]
    fo.write("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

with open(f"{P}/numbers_fm.tex", "w") as fo:
    for k, v in sorted(M.items()):
        fo.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(len(M), "macros"); print(open(f"{P}/numbers_fm.tex").read()); print(open(f"{P}/tables/foundation.tex").read())
