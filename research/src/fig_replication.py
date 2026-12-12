"""Plot panel-level differences and pointwise t intervals from the disjoint panels."""
from pathlib import Path
import json
import sys
from statistics import mean, stdev

import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]/"results"
a,b = [json.loads((root/f"replication_{m}.json").read_bytes())["panels"] for m in ("sscd","dinov2_s14")]
exposures = list(range(0,101,20))
plt.rcParams.update({"font.size":8, "pdf.fonttype":42, "axes.spines.top":False,
                     "axes.spines.right":False, "axes.spines.left":False})
fig, ax = plt.subplots(figsize=(5.45,2.15))
ax.set_axisbelow(True)
ax.grid(axis="y",color="#dce3e7",lw=.5)
ax.axhline(0,color="#353a40",lw=.8)
for k,c,marker in [(1,"#006d66","o"),(5,"#b54a1d","s")]:
    means,half=[],[]
    for level in exposures:
        key=f"k{k}_{level}"
        v=[(x[key]-y[key])/3 for x,y in zip(a,b,strict=True)]
        means.append(mean(v))
        half.append(2.262157*stdev(v)/(len(v)**.5))
        print(key, round(mean(v),3), round(mean(v)-half[-1],3), round(mean(v)+half[-1],3))
    ax.errorbar(exposures,means,yerr=half,marker=marker,capsize=3,color=c,lw=1.5,ms=4,label=f"{k}-NN")
ax.set(xticks=exposures,yticks=[-30,-20,-10,0,10],ylim=(-34,11),xlabel="Queries with a sibling in the gallery (%)",
       ylabel="SSCD minus DINOv2 (pp)")
ax.tick_params(length=0,pad=4)
ax.legend(loc="upper left",ncol=2,frameon=False)
ax.spines["bottom"].set_visible(False)
fig.tight_layout(pad=.45)
fig.savefig(sys.argv[1],metadata={"CreationDate":None})
