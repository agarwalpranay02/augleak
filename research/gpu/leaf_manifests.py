"""Manifests for the two leaf releases (put their folders next to this README as leafA/ and leafB/)."""
import csv, glob, os, re
ROOT = "."; OUT = "data/manifests"; os.makedirs(OUT, exist_ok=True)


def write(name, rows, fields):
    with open(f"{OUT}/{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(name, len(rows), "rows")


# Leaf-A: 15 variants per source photo, names <cls>_<id>_v<k>.jpg
rows = []
for p in sorted(glob.glob(f"{ROOT}/leafA/**/*.jpg", recursive=True)):
    m = re.match(r"(.+)_(\d+)_v(\d+)\.jpg$", os.path.basename(p))
    lab = os.path.basename(os.path.dirname(p))
    rows.append(dict(path=p, label=lab, group=f"{lab}/{m.group(2)}", variant=f"v{m.group(3)}"))
write("leafA", rows, ["path", "label", "group", "variant"])

# Leaf-B: 16 named transforms per source photo, names <cls>_<id>_<Transform>.jpg
rows = []
for p in sorted(glob.glob(f"{ROOT}/leafB/**/*.jpg", recursive=True)):
    lab = os.path.basename(os.path.dirname(p))
    m = re.match(rf"{re.escape(lab)}_(\d+)_(.+)\.jpg$", os.path.basename(p))
    rows.append(dict(path=p, label=lab, group=f"{lab}/{m.group(1)}", variant=m.group(2)))
write("leafB", rows, ["path", "label", "group", "variant"])
