"""Agreement between a second rater and the judging author on the audit pairs.

A second rater judges the pairs listed in results/author_judgements_key.json without seeing
results/author_judgements_answers.json, and saves answers in the same format
({"answers": {"<id>": "same" | "different" | "unsure"}}). Then
    python src/rater_agreement.py second_rater_answers.json
prints raw agreement and Cohen's kappa on the pairs both raters decided, and writes
output/rater2.tex with the numbers for the paper.
"""
import json, os, sys
key = json.load(open("results/author_judgements_key.json"))
A = json.load(open("results/author_judgements_answers.json"))["answers"]
B = json.load(open(sys.argv[1]))["answers"]
ids = [str(k.get("id", f"P{i:03d}")) for i, k in enumerate(key)]
both = [i for i in ids if A.get(i) in ("same", "different") and B.get(i) in ("same", "different")]
agree = sum(A[i] == B[i] for i in both) / len(both)
pa = sum(A[i] == "same" for i in both) / len(both); pb = sum(B[i] == "same" for i in both) / len(both)
pe = pa * pb + (1 - pa) * (1 - pb); kappa = (agree - pe) / (1 - pe)
print(f"{len(both)} pairs decided by both; agreement {100 * agree:.1f}%, Cohen's kappa {kappa:.2f}")
os.makedirs("output", exist_ok=True)
open("output/rater2.tex", "w").write(f"\\newcommand{{\\numRaterPairs}}{{{len(both)}}}\\newcommand{{\\numRaterAgree}}{{{100 * agree:.1f}\\%}}\\newcommand{{\\numRaterKappa}}{{{kappa:.2f}}}\n")
