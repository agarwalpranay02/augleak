"""Download what the GPU runs need: CIFAR-10 images, the CLIP ViT-B/32 weights and the SSCD model.
DINOv2 is fetched by torch.hub on first use. Safe to re-run: finished steps are skipped."""
import csv, glob, os, shutil, subprocess, sys, urllib.request, zipfile

os.makedirs("weights", exist_ok=True); os.makedirs("data/manifests", exist_ok=True); os.makedirs("logs", exist_ok=True)


def fetch(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("have", dst); return True
    print("downloading", url, flush=True)
    try:
        urllib.request.urlretrieve(url, dst + ".part"); os.replace(dst + ".part", dst); return True
    except Exception as e:
        print("  failed:", e); return False


# CIFAR-10 as image folders (the layout the paper's manifests use)
root = "yoongikim/cifar-10-images"
if not os.path.isdir(f"{root}/test"):
    os.makedirs("yoongikim", exist_ok=True)
    if fetch("https://github.com/YoongiKim/CIFAR-10-images/archive/refs/heads/master.zip", "yoongikim/cifar.zip"):
        with zipfile.ZipFile("yoongikim/cifar.zip") as z:
            z.extractall("yoongikim")
        shutil.move("yoongikim/CIFAR-10-images-master", root); os.remove("yoongikim/cifar.zip")
rows = []
for split in ("train", "test"):
    for p in sorted(glob.glob(f"{root}/{split}/*/*.jpg")):
        rows.append(dict(path=p.replace("\\", "/"), label=os.path.basename(os.path.dirname(p)), split=split))
assert len(rows) == 60000, f"expected 60,000 CIFAR-10 images, found {len(rows)}"
with open("data/manifests/cifar10.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["path", "label", "split"]); w.writeheader(); w.writerows(rows)
if not os.path.exists("data/cifar_aug.npz"):
    print("building CIFAR-Aug (a few minutes)", flush=True)
    subprocess.check_call([sys.executable, "src/cifar_aug.py"])

# weights
ok = fetch("https://github.com/mlfoundations/open_clip/releases/download/v0.2-weights/vit_b_32-quickgelu-laion400m_e32-46683a32.pt",
           "weights/vit_b_32-quickgelu-laion400m_e32.pt")
if not ok:   # same weights through open_clip's own downloader
    import open_clip, torch
    m, _, _ = open_clip.create_model_and_transforms("ViT-B-32-quickgelu", pretrained="laion400m_e32")
    torch.save(m.state_dict(), "weights/vit_b_32-quickgelu-laion400m_e32.pt")
    open("weights/SKIP_SHA", "w").write("CLIP weights saved from open_clip's downloader\n")
fetch("https://dl.fbaipublicfiles.com/sscd-copy-detection/sscd_disc_mixup.torchscript.pt", "weights/sscd_disc_mixup.torchscript.pt")
print("prepare: done")
