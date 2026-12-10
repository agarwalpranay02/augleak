"""Table and in-text numbers for PlantDoc-Aug (results/inflation_plantdoc_aug.jsonl)."""
import json, os, numpy as np
RES = "results"; P = os.environ.get("AUGLEAK_OUT", "output")
R = [json.loads(l) for l in open(f"{RES}/inflation_plantdoc_aug.jsonl")]
names = {"mobilenetv3": "MobileNetV3-L", "effnet_b0": "EfficientNet-B0"}
f = lambda v: f"{100 * np.mean(v):.1f}"
rows, M = [], {}
for b in ("mobilenetv3", "effnet_b0"):
    for s in ("weak", "medium", "strong"):
        g = {sp: [r for r in R if r["backbone"] == b and r["strength"] == s and r["split"] == sp] for sp in ("random", "group")}
        if not g["random"] or not g["group"]:
            continue
        rows.append(f"{s} & {names[b]} & {f([r['acc_lp'] for r in g['random']])} & {f([r['acc_lp'] for r in g['group']])} & {f([r['fresh_lp'] for r in g['random']])}"
                    f" & {f([r['acc_1nn'] for r in g['random']])} & {f([r['acc_1nn'] for r in g['group']])} & {f([r['fresh_1nn'] for r in g['random']])} \\\\")
        if b == "mobilenetv3":
            k = s.capitalize()
            M[f"numPDA{k}LPrep"] = f([r['acc_lp'] for r in g['random']]); M[f"numPDA{k}LPfresh"] = f([r['fresh_lp'] for r in g['random']])
            M[f"numPDA{k}NNrep"] = f([r['acc_1nn'] for r in g['random']]); M[f"numPDA{k}NNfresh"] = f([r['fresh_1nn'] for r in g['random']])
gw=[r for r in R if r["backbone"]=="mobilenetv3" and r["strength"]=="weak"]
M["numPDAWeakNNgap"] = f"{100*(np.mean([r['acc_1nn'] for r in gw if r['split']=='random'])-np.mean([r['fresh_1nn'] for r in gw if r['split']=='random'])):.0f}"
M["numPDAfresh"] = str(R[0]["n_fresh"])
os.makedirs(f"{P}/tables", exist_ok=True)
with open(f"{P}/tables/plantdoc_aug.tex", "w") as fo:
    fo.write("\\begin{table}[h]\n\\centering\\small\n\\caption{\\textbf{PlantDoc-Aug: full-resolution field photographs.} Each of the $2{,}342$ PlantDoc training photographs in $8$ versions at $160$ pixels (edits of CIFAR-Aug, scaled to the image size), $27$ classes, frozen backbones, mean of 3 seeds. "
             f"Fresh: the {R[0]['n_fresh']} official test photographs that have no known or detected copy in training, scored by the random-split model. Accuracy in \\%.}}\n\\label{{tab:pdaug}}\n")
    fo.write("\\begin{tabular}{@{}llrrrrrr@{}}\n\\toprule\n & & \\multicolumn{3}{c}{linear probe} & \\multicolumn{3}{c}{1-NN} \\\\\n\\cmidrule(lr){3-5}\\cmidrule(l){6-8}\nedits & backbone & random & group & fresh & random & group & fresh \\\\\n\\midrule\n")
    fo.write("\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")
with open(f"{P}/numbers_pdaug.tex", "w") as fo:
    for k in sorted(M):
        fo.write(f"\\newcommand{{\\{k}}}{{{M[k]}}}\n")
print(open(f"{P}/tables/plantdoc_aug.tex").read()); print(M)
