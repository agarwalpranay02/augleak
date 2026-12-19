"""Generate the revised manuscript tables from saved evaluations (standard library only)."""
import argparse
import json
from pathlib import Path
from statistics import mean, stdev

RESULTS = Path(__file__).resolve().parents[1] / "results"
def table(out, name, headers, rows):
    align = "l" + "r" * (len(headers) - 1)
    body = [r"\begin{tabular}{@{}" + align + r"@{}}", r"\toprule",
            " & ".join(headers) + r" \\", r"\midrule"]
    for row in rows:
        assert len(row) == len(headers)
        body.append(" & ".join(map(str, row)) + r" \\")
    body.extend([r"\bottomrule", r"\end{tabular}"])
    (out / (name + ".tex")).write_text("\n".join(body) + "\n", encoding="utf-8")



import sys
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
from crossover_tables import render_all
render_all(RESULTS,out,table)
sys.path.insert(0,str(RESULTS.parent/"transfer"))
from transfer_tables import render
render(RESULTS.parent/"transfer"/"summary",out)
sys.path.insert(0,str(RESULTS.parent/"large"))
from higher_table import generate
generate(RESULTS.parent/"large"/"statistics"/"summary.csv",out)
