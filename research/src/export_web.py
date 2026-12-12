"""Export every result shown in the web app as one compact JSON file (apps/web/src/data/paper.json).

Run from research/:  python src/export_web.py [--out ../apps/web/src/data/paper.json]
Everything is read from results/; nothing is typed by hand.
"""
import argparse, json, os
import numpy as np

RES = "results"


def jl(f):
    return [json.loads(l) for l in open(f)] if os.path.exists(f) else []


def ms(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return None
    m = float(np.mean(v)); h = float(1.96 * np.std(v, ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0
    return [round(m, 4), round(h, 4)]


def sel(R, **kw):
    return [r for r in R if all(r.get(k) == v for k, v in kw.items())]


out = {}

# ---- inflation on CIFAR-Aug: reported vs fresh vs group, per backbone/strength/probe/k
inf = {}
for bb in ("mobilenetv3", "clip_b32"):
    R = jl(f"{RES}/inflation_cifar_{bb}.jsonl")
    if not R:
        continue
    d = {}
    for st in ("weak", "medium", "strong"):
        for pr in ("linear", "knn1"):
            rows = []
            for k in (1, 2, 4, 8, 16):
                s = sel(R, strength=st, probe=pr, n_src=2000, k=k)
                if not s:
                    continue
                rows.append(dict(k=k, reported=ms([x["acc_random"] for x in s]), fresh=ms([x["fresh_random_model"] for x in s]),
                                 group=ms([x["acc_group"] for x in s]), exposure=ms([x["q_emp"] for x in s]),
                                 exposure_theory=round(s[0]["q_theory"], 6)))
            d[f"{st}/{pr}"] = rows
    size = {}
    for st in ("weak", "medium", "strong"):
        for pr in ("linear", "knn1"):
            size[f"{st}/{pr}"] = [dict(n_src=n, reported=ms([x["acc_random"] for x in sel(R, strength=st, probe=pr, n_src=n, k=16)]),
                                       fresh=ms([x["fresh_random_model"] for x in sel(R, strength=st, probe=pr, n_src=n, k=16)]))
                                  for n in (500, 1000, 2000) if sel(R, strength=st, probe=pr, n_src=n, k=16)]
    inf[bb] = dict(curves=d, size=size, seeds=len({r["seed"] for r in R}))
out["inflation"] = inf

# ---- real releases (random vs group split)
real = []
for name, lab in (("leafA", "Leaf-A"), ("leafB", "Leaf-B")):
    for bb in ("mobilenetv3", "effnet_b0"):
        R = jl(f"{RES}/inflation_{name}_{bb}.jsonl")
        if not R:
            continue
        for pr in ("linear", "knn1"):
            s = sel(R, probe=pr)
            real.append(dict(release=lab, backbone=bb, probe=pr, random=ms([x["acc_random"] for x in s]), group=ms([x["acc_group"] for x in s]),
                             exposure=ms([x["q_emp"] for x in s]), n=s[0]["n"], groups=s[0]["groups"], k=s[0]["k"]))
cov = json.load(open(f"{RES}/audit_covidcxr.json"))
for bb, v in cov.get("splits_by_backbone", {}).items():
    S = v["splits"]
    for pr, key in (("linear", "acc_lp"), ("knn1", "acc_1nn")):
        real.append(dict(release="COVID-CXR", backbone=bb, probe=pr, random=ms([x[key] for x in S if x["split"] == "image-level"]),
                         group=ms([x[key] for x in S if x["split"] == "patient-level"]), exposure=ms([x["q"] for x in S if x["split"] == "image-level"]),
                         n=cov["n"], groups=cov["n_patients"], k=None))
out["real"] = real

# ---- which siblings are exploited (accuracy vs similarity of the closest training sibling)
EDGES = [0.0, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.001]
expl = {}
for key, lab in (("leafA", "Leaf-A"), ("leafB", "Leaf-B"), ("cifar-aug-medium-k8", "CIFAR-Aug medium")):
    f = f"{RES}/exploit_{key}_mobilenetv3.json"
    if not os.path.exists(f):
        continue
    e = json.load(open(f)); cur = {}
    for pr in ("linear", "knn1"):
        s = np.array([r["sib"] for r in e["recs"] if r["probe"] == pr]); c = np.array([r["correct"] for r in e["recs"] if r["probe"] == pr], float)
        pts = []
        for a, b in zip(EDGES[:-1], EDGES[1:]):
            m = (s >= a) & (s < b)
            if m.sum() < 30:
                continue
            p = c[m].mean(); se = np.sqrt(p * (1 - p) / m.sum())
            pts.append(dict(x=round(float(np.median(s[m])), 4), acc=round(float(p), 4), lo=round(float(p - 1.96 * se), 4), hi=round(float(p + 1.96 * se), 4), n=int(m.sum())))
        cur[pr] = dict(points=pts, group=round(float(np.mean([x["acc"] for x in e["clean"] if x["probe"] == pr])), 4))
    expl[lab] = cur
out["exploit"] = expl

# ---- detection against known groups
NAMES = {"phash": "pHash", "phash_d4": "pHash, dihedral search", "sem": "ImageNet embedding", "inv": "Invariant embedding",
         "struct": "Structure view", "pix": "AugLeak (structure + hash)", "all": "AugLeak (+ invariant)",
         "inv_clip_b32": "CLIP ViT-B/32 embedding", "all_clip_b32": "AugLeak (+ CLIP view)"}
NAMES.update(pix_variants="AugLeak (structure + hash)", sem_sscd="SSCD, calibrated", all_sscd="AugLeak + SSCD",
             sem_dinov2_s14="DINOv2, calibrated", all_dinov2_s14="AugLeak + DINOv2")
det = {}
for key, lab in (("leafA", "Leaf-A"), ("leafB", "Leaf-B"), ("cifaraug10-weak", "CIFAR-Aug weak"), ("cifaraug10-medium", "CIFAR-Aug medium"), ("cifaraug10-strong", "CIFAR-Aug strong")):
    f = f"{RES}/detect_{key}.json"
    if not os.path.exists(f):
        continue
    d = json.load(open(f))["methods"]; mm = {}
    gpu_file = f"{RES}/detect_{key}_gpu.json"
    if os.path.exists(gpu_file):
        gpu = json.load(open(gpu_file))["methods"]
        d.update(gpu)
    if key == "leafB":
        d["pix_variants"] = json.load(open(f"{RES}/detect_leafB_variants_pix.json"))["methods"]["pix"]
    for m, v in d.items():
        if m not in NAMES or "AP" not in v:
            continue
        P, R = v["curve"]["P"], v["curve"]["R"]
        idx = np.unique(np.linspace(0, len(P) - 1, 60).astype(int))
        mm[m] = dict(name=NAMES[m], ap=round(v["AP"], 4),
                     curve=[[round(R[i], 4), round(P[i], 4)] for i in idx],
                     at={a: dict(hit=round(p["img_sibling_link"], 4), false_link=round(p["img_false_link"], 5), residual=round(p["residual_leak"], 4),
                                 precision=round(p["P"], 4), recall=round(p["R"], 4))
                         for a, p in v["parts"].items()},
                     variants={k_: round(x, 4) for k_, x in v["parts"].get("0.001", {}).get("variant_recall", {}).items()} if key == "leafB" else None)
    if key == "leafB":
        det["Leaf-B (15 variants)"] = {k: mm.pop(k) for k in list(mm) if k.endswith(("_sscd", "_dinov2_s14"))}
        det["Leaf-B (15 variants)"]["pix"] = mm.pop("pix_variants")
    det[lab] = mm
out["detect"] = det

# ---- protocols without metadata
prot = []
for key, lab in (("leafA", "Leaf-A"), ("leafB", "Leaf-B"), ("cifaraug10-medium", "CIFAR-Aug medium"), ("cifaraug10-strong", "CIFAR-Aug strong")):
    R = jl(f"{RES}/protocol_{key}.jsonl")
    if not R:
        continue
    for views in sorted({r["views"] for r in R}):
        s = [r for r in R if r["views"] == views and abs(r["alpha"] - 0.01) < 1e-12]
        if not s:
            continue
        row = dict(release=lab, views=views)
        oracle = {pr: np.mean([r[pr] for r in s if r["protocol"] == "oracle"]) for pr in ("acc_lp", "acc_1nn")}
        for proto in ("naive", "dgroup", "filter"):
            t = [r for r in s if r["protocol"] == proto]
            if not t:
                continue
            row[proto] = dict(lp=round(100 * (np.mean([r["acc_lp"] for r in t]) - oracle["acc_lp"]), 2),
                              nn=round(100 * (np.mean([r["acc_1nn"] for r in t]) - oracle["acc_1nn"]), 2),
                              exposed=round(float(np.mean([r["residual_leak"] for r in t])), 4), kept=round(float(np.mean([r["retained"] for r in t])), 4))
        prot.append(row)
out["protocols"] = prot

# ---- audits of public releases
aud = {}
bt = json.load(open(f"{RES}/audit_braintumor.json"))
aud["brain-mri"] = dict(n_train=bt["n_train"], n_test=bt["n_test"], exact=bt["exact_test_in_train_same"],
                        flags={a: dict(n=v["n_flagged"], share=round(v["frac_test_flagged"], 4), cross=round(v["frac_crossclass_flagged"], 4)) for a, v in bt["flags"].items()},
                        probes={b: dict(all=round(v["acc_lp_all"], 4), flagged=round(v["0.01"]["acc_lp_flagged"], 4), clean=round(v["0.01"]["acc_lp_clean"], 4)) for b, v in bt.get("probes", {}).items()})
pd_ = json.load(open(f"{RES}/audit_plantdoc.json"))
aud["plantdoc"] = dict(n_train=pd_["n_train"], n_test=pd_["n_test"], exact_same=pd_["exact_test_in_train_same"], exact_cross=pd_["exact_test_in_train_cross"])
aud["covid-cxr"] = dict(n=cov["n"], patients=cov["n_patients"], share_with_sibling=round(cov["frac_imgs_with_same_patient_sibling"], 4))
for name in ("cifar10", "fruits360"):
    f = f"{RES}/audit_{name}.json"
    if os.path.exists(f):
        a = json.load(open(f))
        aud[name] = dict(n_train=a["n_train"], n_test=a["n_test"], flags={k: dict(n=v["n_flagged"], share=round(v["frac_test_flagged"], 4)) for k, v in a["flags"].items()},
                         exact=a.get("exact_test_in_train_same"))
for name, f in (("leafA", "repeats_leafA.json"), ("leafB", "repeats_leafB.json")):
    if os.path.exists(f"{RES}/{f}"):
        r = json.load(open(f"{RES}/{f}"))
        aud[name] = dict(sources=r.get("n_sources"), linked=r.get("linked", {}), cross_class=len(r.get("exact_cross_class_sources", [])))
for name, f, fld in (("plantdoc", "plantdoc_manual.json", "same_photo"), ("brain-mri", "braintumor_manual.json", "near_duplicate"),
                     ("cifar10", "cifar10_manual.json", "near_duplicate"), ("covid-cxr", "covid_manual.json", "same_radiograph"),
                     ("fruits360", "fruits360_manual.json", "same_object"), ("leafA", "repeats_leafA_manual.json", "same_leaf"),
                     ("leafB", "repeats_leafB_manual.json", "same_leaf")):
    if os.path.exists(f"{RES}/{f}"):
        p = json.load(open(f"{RES}/{f}"))["pairs"]
        aud.setdefault(name, {})["inspected"] = dict(n=len(p), yes=int(sum(bool(q.get(fld)) for q in p)))
sj = f"{RES}/second_judge_summary.json"
if os.path.exists(sj):
    out["second_judge"] = json.load(open(sj))
out["audits"] = aud

# ---- fine-tuning
ft = jl(f"{RES}/finetune.jsonl") + jl(f"{RES}/finetune_vit.jsonl")
fto = []
for r in ft:
    r.setdefault("arch", "mobilenetv3")
for ds, arch in sorted({(r["dataset"], r["arch"]) for r in ft}):
    for sp in ("random", "group"):
        s = [r for r in ft if r["dataset"] == ds and r["arch"] == arch and r["split"] == sp]
        if s:
            fto.append(dict(dataset=ds, backbone=arch, split=sp, acc=ms([r["acc"] for r in s]), fresh=ms([r.get("fresh_acc") for r in s]), seeds=len(s)))
out["finetune"] = fto
paired = json.load(open(f"{RES}/paired_exposure.json"))
out["paired"] = {
    key: {condition: round(100 * np.mean([r[condition] for r in rows]), 4)
          for condition in ("clean", "exposed")}
    for key, rows in paired.items()
}

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="../apps/web/src/data/paper.json")
a = ap.parse_args()
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(out, open(a.out, "w"), separators=(",", ":"))
print(a.out, os.path.getsize(a.out) // 1024, "KB", list(out))
