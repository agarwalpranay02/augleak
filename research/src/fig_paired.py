"""Paired gallery intervention. Draw the ten randomisations behind each mean."""
import argparse
import json
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path)
args = parser.parse_args()
data = json.loads((Path(__file__).resolve().parents[1] / "results/paired_exposure.json").read_bytes())
plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False})
fig, axes = plt.subplots(1, 3, sharey=True, figsize=(5.5, 2.4))
for ax, level in zip(axes, ("weak", "medium", "strong")):
    ax.set_axisbelow(True)
    ax.grid(axis="y", linewidth=.6, color="#dce3e7")
    ax.set_xticks([0, 1], ["Other\nsources", "With\nsiblings"])
    ax.set_xlim(-.16, 1.16)
    ax.set_ylim(.20, 1.05)
    ax.set_yticks([.2, .4, .6, .8, 1.0])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.tick_params(length=0, pad=4)
    ax.spines["bottom"].set_color("#aebbc2")
    ax.set_title(level.capitalize() + " edits", fontweight="bold", fontsize=9)
    for model, name, colour, marker in [("sscd", "SSCD", "#126560", "o"), ("dinov2_s14", "DINOv2", "#ad4714", "s")]:
        rows = data[f"{model}/{level}"]
        for row in rows:
            ax.plot([0, 1], [row["clean"], row["exposed"]], color=colour, alpha=.18, lw=.65)
        averages = [mean(row[k] for row in rows) for k in ("clean", "exposed")]
        ax.plot([0, 1], averages, color=colour, marker=marker, label=name, lw=1.6,
                markersize=4, markeredgewidth=.5, markeredgecolor="white")
axes[0].set_ylabel("1-NN accuracy")
fig.legend(*axes[0].get_legend_handles_labels(), ncol=2, frameon=False, loc="lower center")
fig.subplots_adjust(left=.115, right=.98, top=.84, bottom=.30, wspace=.16)
fig.savefig(args.out, metadata={"CreationDate": None})

