"""How far apart, in the release's own numbering, are the source photographs that AugLeak links?

For the 60 top-ranked cross-source pairs of canonical copies in each leaf release
(results/repeats_<name>.json), report the distance between the two source numbers in the file
names. Photographs taken one after another get consecutive numbers, so repeat shots of one leaf
show up as small distances. For comparison, the chance that two different photographs drawn at
random from a class of n sources numbered 1..n are at most D apart is 2*(D*n - D*(D+1)/2) / (n*(n-1)).
Writes results/leaf_numbering.json.
"""
import json
import re
import statistics

PAT = {"leafA": lambda fn, lab: re.match(r"(.+)_(\d+)_v(\d+)\.jpg$", fn).group(2),
       "leafB": lambda fn, lab: re.match(rf"{re.escape(lab)}_(\d+)_(.+)\.jpg$", fn).group(1)}


def source(name, path):
    parts = path.split("/")
    return parts[-2], int(PAT[name](parts[-1], parts[-2]))


def p_within(n, d):
    return 2 * (d * n - d * (d + 1) / 2) / (n * (n - 1))


out = {}
for name in ("leafA", "leafB"):
    rep = json.load(open(f"results/repeats_{name}.json"))
    top = rep["pairs"][:60]
    dist, same_class = [], 0
    for q in top:
        (ca, ia), (cb, ib) = source(name, q["a"]), source(name, q["b"])
        same_class += ca == cb
        dist.append(abs(ia - ib))
    out[name] = dict(n_pairs=len(top), same_class=same_class, linked_sources_at_1e2=rep["linked"]["0.01"],
                     within_1=sum(d <= 1 for d in dist), within_2=sum(d <= 2 for d in dist),
                     within_5=sum(d <= 5 for d in dist), median=statistics.median(dist),
                     chance_within_5_class_of_100=p_within(100, 5))
    print(name, out[name])
json.dump(out, open("results/leaf_numbering.json", "w"), indent=1)
