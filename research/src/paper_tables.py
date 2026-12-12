"""Generate the revised manuscript tables from saved evaluations (standard library only)."""
import argparse
import json
from pathlib import Path
from statistics import mean, stdev

RESULTS = Path(__file__).resolve().parents[1] / "results"
DATASETS = [
    ("cifaraug10-weak", "CIFAR, weak"), ("cifaraug10-medium", "CIFAR, medium"),
    ("cifaraug10-strong", "CIFAR, strong"), ("leafA", "Ridge gourd"),
    ("leafB", "Brinjal, variants"),
]


def load(name):
    return json.loads((RESULTS / (name + ".json")).read_bytes())


def lines(name):
    return [json.loads(row) for row in (RESULTS / (name + ".jsonl")).read_bytes().splitlines()]


def table(out, name, headers, rows):
    align = "l" + "r" * (len(headers) - 1)
    body = [r"\begin{tabular}{@{}" + align + r"@{}}", r"\toprule",
            " & ".join(headers) + r" \\", r"\midrule"]
    for row in rows:
        assert len(row) == len(headers)
        body.append(" & ".join(map(str, row)) + r" \\")
    body.extend([r"\bottomrule", r"\end{tabular}"])
    (out / (name + ".tex")).write_text("\n".join(body) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    out = p.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    recovery = load("gpu_recovery")
    ap, partitions, sensitivity = [], [], []
    for dataset, label in DATASETS:
        g = recovery[dataset]
        gpu = load("detect_" + dataset + "_gpu")
        assert (gpu["n"], gpu["groups"]) == (g["n"], g["sources"])
        source = "detect_leafB_variants_pix" if dataset == "leafB" else "detect_" + dataset
        pixel = load(source)
        assert pixel["n"] == gpu["n"]
        raw = g["raw_cosine"]
        scores = [pixel["methods"]["pix"]["AP"], raw["sscd"], gpu["methods"]["sem_sscd"]["AP"],
                  gpu["methods"]["all_sscd"]["AP"], raw["dinov2_s14"], gpu["methods"]["sem_dinov2_s14"]["AP"],
                  gpu["methods"]["all_dinov2_s14"]["AP"]]
        ap.append([label] + [f"{v:.3f}" for v in scores])
        for alpha in ("0.01", "0.001", "0.0001"):
            geom = g["partitions"]["all_sscd"][alpha]
            observed = gpu["methods"]["all_sscd"]["parts"][alpha]
            assert geom["components"] == observed["n_components"]
            metrics = [geom["whole"], geom["exact"], geom["largest"], geom["conditional_exposure"],
                       observed["residual_leak"], observed["img_false_link"]]
            vals = [f"{100*v:.1f}" for v in metrics]
            if alpha == "0.001":
                partitions.append([label] + vals)
            sensitivity.append([label, alpha] + vals)
    table(out,"ap",["Release","Pixels","S raw","S cal.","S fused","D raw","D cal.","D fused"],ap)
    headers = ["Whole","Exact","Largest","Pred.","Observed","False link"]
    table(out,"groups",["Release"] + headers,partitions)
    table(out,"sensitivity",["Release",r"$\alpha$"] + headers,sensitivity)
    rows = lines("finetune_vit")
    train, seeds = [], []
    for strength in ("weak","medium"):
        for split in ("random","group"):
            sample = sorted((r for r in rows if r["dataset"] == f"cifar-aug-{strength}-k8" and r["split"] == split),key=lambda r:r["seed"])
            assert [r["seed"] for r in sample] == [0,1,2]
            obs = [[100*r["acc"],100*r["fresh_acc"],100*(r["acc"]-r["fresh_acc"])] for r in sample]
            train.append([strength,split] + [f"{mean(x):.2f} $\\pm$ {stdev(x):.2f}" for x in zip(*obs)])
            seeds.extend([[strength,split,r["seed"],f"{v[0]:.2f}",f"{v[1]:.2f}",f"{r['train_minutes']:.1f}"] for r,v in zip(sample,obs)])
    table(out,"vit",["Edits","Training split","Internal test","Fresh test","Paired gap"],train)
    table(out,"seeds",["Edits","Training split","Seed","Internal test","Fresh test","Minutes"],seeds)
    paired = load("paired_exposure")
    swaps = []
    for key, sample in paired.items():
        assert [r["seed"] for r in sample] == list(range(10))
        model, strength = key.split("/")
        delta = [(r["gained"] - r["lost"]) / 20 for r in sample]
        assert all(abs((r["exposed"] - r["clean"]) * 100 - d) < 1e-8 for r, d in zip(sample, delta))
        swaps.append(["SSCD" if model == "sscd" else "DINOv2", strength,
                      f"{100 * mean(r['clean'] for r in sample):.2f}",
                      f"{100 * mean(r['exposed'] for r in sample):.2f}",
                      f"{mean(delta):.2f} $\\pm$ {stdev(delta):.2f}"])
    table(out, "paired", ["Features", "Edits", "Other sources", "With siblings", "Paired change"], swaps)
    replicate_tables(out)
    from selection_summary import make_tables
    make_tables(RESULTS,out,table)
    field = lines("inflation_plantdoc_aug")
    plant = []
    for bb,name in (("mobilenetv3","MobileNetV3"),("effnet_b0","EfficientNet")):
        for strength in ("weak","medium","strong"):
            samples=[[r for r in field if (r["backbone"],r["strength"],r["split"])==(bb,strength,sp)] for sp in ("random","group")]
            assert all(sorted(r["seed"] for r in sample)==[0,1,2] for sample in samples)
            cells=[100*mean(r[k] for r in samples[i]) for probe in ("lp","1nn") for i,k in [(0,"acc_"+probe),(1,"acc_"+probe),(0,"fresh_"+probe)]]
            plant.append([name,strength]+[f"{v:.1f}" for v in cells])
    table(out,"field",["Backbone","Edits","LP rand.","Group","Holdout","1-NN rand.","Group","Holdout"],plant)


def replicate_tables(out):
    names = {"sscd":"SSCD", "dinov2_s14":"DINOv2", "clip_b32":"CLIP"}
    runs = {m:load("replication_"+m) for m in names}
    assert len({r["manifest"] for r in runs.values()}) == 1
    rows, field = [], load("field_transfer")
    for k in (1,5):
        for model, label in names.items():
            panels = runs[model]["panels"]
            assert len(panels) == 10
            vals = [mean(p[f"k{k}_{l}"] for p in panels)/3 for l in (0,20,40,60,80,100,"own")]
            rows.append([label,k]+[f"{v:.2f}" for v in vals])
    table(out,"replication",["Encoder","$k$","0","20","40","60","80","100","Own"],rows)
    rows = []
    for model in ("sscd","dinov2_s14"):
        assert len(field[model]) == 10
        rows.append([names[model]]+[f"{mean(p[key] for p in field[model])/8.5:.2f}" for key in ("k1_0","k1_100","k5_0","k5_100")])
    table(out,"transfer",["Encoder","1-NN control","1-NN exposed","5-NN control","5-NN exposed"],rows)


if __name__ == "__main__":
    main()

