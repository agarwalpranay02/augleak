"""Run the GPU experiments for the paper and pack the results.

1. SSCD and DINOv2 embeddings of CIFAR-Aug (and of Leaf-A/Leaf-B if their folders are here),
   then copy detection with each embedding alone (sem_<x>) and combined with AugLeak's views (all_<x>).
2. End-to-end fine-tuning of the CLIP ViT-B/32 image tower at 224 px on CIFAR-Aug (weak and
   medium edits, k = 8, 3 seeds, random and group split), scored on fresh photographs.
Finished steps are skipped on re-run. Results go to augleak_gpu_results.zip.
"""
import glob, json, os, subprocess, sys, time, zipfile
import torch

PY = sys.executable
if os.path.exists("weights/SKIP_SHA"):
    os.environ["AUGLEAK_SKIP_SHA"] = "1"
os.makedirs("results", exist_ok=True)
os.makedirs("logs", exist_ok=True); os.makedirs("features", exist_ok=True)
print("GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none (this will be slow)", flush=True)
DONE = "logs/done.json"
done = set(json.load(open(DONE))) if os.path.exists(DONE) else set()


def step(name, args):
    if name in done:
        print("skip", name); return
    print(f"== {name}", flush=True); t = time.time()
    with open(f"logs/{name}.log", "w") as log:
        r = subprocess.run([PY, "-u"] + args, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode == 0:
        done.add(name); json.dump(sorted(done), open(DONE, "w"))
        print(f"   ok ({(time.time() - t) / 60:.1f} min)", flush=True)
    else:
        raise RuntimeError(f"{name} failed. See logs/{name}.log")


embs = [e for e in ("sscd", "dinov2_s14") if e != "sscd" or os.path.exists("weights/sscd_disc_mixup.torchscript.pt")]
for e in embs:
    step(f"extract_cifaraug_{e}", ["src/extract.py", "--npz", "data/cifar_aug.npz", "--keys", "weak,medium,strong",
                                   "--backbone", e, "--size", "224", "--name", "cifaraug"])
    for s in ("weak", "medium", "strong"):
        step(f"detect_cifaraug10-{s}_{e}", ["src/exp_detect.py", "--name", f"cifaraug10-{s}", "--emb", e, "--methods", "sem,all"])

if os.path.isdir("leafA") and os.path.isdir("leafB"):
    step("manifests_leaf", ["gpu/leaf_manifests.py"])
    for name in ("leafA", "leafB"):
        for e in embs:
            step(f"extract_{name}_{e}", ["src/extract.py", "--manifest", f"data/manifests/{name}.csv", "--backbone", e,
                                         "--size", "224", "--name", name])
            step(f"detect_{name}_{e}", ["src/exp_detect.py", "--name", name, "--emb", e, "--methods", "sem,all"])
else:
    print("leafA/ and leafB/ not found: skipping the leaf releases (see README_GPU.md)")

size = os.environ.get("VIT_SIZE", "224")
for s in ("medium", "weak"):
    for seed in (0, 1, 2):
        step(f"vit_{s}_seed{seed}", ["src/finetune_vit.py", "--size", size, "--k", "8", "--strength", s, "--epochs", "3",
                                     "--seeds", str(seed), "--lr", "5e-5"])

with zipfile.ZipFile("augleak_gpu_results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in glob.glob("results/detect_*.json") + ["results/finetune_vit.jsonl"] + glob.glob("logs/*"):
        z.write(f)
print("\nAll done. Send augleak_gpu_results.zip back.", "Failed steps:", [n for n in os.listdir("logs") if n.endswith(".log") and n[:-4] not in done])
