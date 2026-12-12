"""End-to-end fine-tuning of a vision transformer on CIFAR-Aug: random vs group split.

The model is the image tower of CLIP ViT-B/32 (open_clip, LAION-400M weights), with a linear
classification head on the image embedding. Every parameter is trained. Inputs are CIFAR images
resized to --size pixels; the positional embedding is resampled to the matching patch grid.
The same model is also scored on fresh CIFAR-10 test photographs, so the accuracy a random split
reports can be compared with the accuracy on new photographs. Protocol as in finetune.py
(AdamW, one-cycle schedule, label smoothing 0.1, horizontal flips, batch 64), with a learning
rate suited to fine-tuning a pretrained transformer.
"""
import argparse, json, os, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(__file__))
import backbones
from leaklib import random_split, group_split, leaked_mask
from finetune import preload

torch.set_num_threads(2)
RES = "results"
DEV = "cuda" if torch.cuda.is_available() else "cpu"
MEAN = torch.tensor(backbones.CLIP_MEAN).view(1, 3, 1, 1).to(DEV)
STD = torch.tensor(backbones.CLIP_STD).view(1, 3, 1, 1).to(DEV)


def norm(xb):
    return (xb.to(DEV, non_blocking=True).float() / 255. - MEAN) / STD


class ViTClassifier(nn.Module):
    def __init__(self, size, n_classes, name="clip_b32"):
        super().__init__()
        tower = backbones.load(name)          # ClipImage, checksum-verified weights
        v = tower.m.visual
        pe = v.positional_embedding.data
        g0, g1 = v.grid_size[0], size // v.patch_size[0]
        grid = pe[1:].reshape(1, g0, g0, -1).permute(0, 3, 1, 2)
        grid = F.interpolate(grid, size=(g1, g1), mode="bicubic", align_corners=False)
        v.positional_embedding = nn.Parameter(torch.cat([pe[:1], grid.permute(0, 2, 3, 1).reshape(g1 * g1, -1)]))
        v.grid_size, v.image_size = (g1, g1), (size, size)
        self.visual = v
        self.head = nn.Linear(v.proj.shape[1] if v.proj is not None else v.positional_embedding.shape[1], n_classes)

    def forward(self, x):
        return self.head(self.visual(x))


def evaluate(model, T, y, bs=128):
    model.eval(); out = []
    with torch.inference_mode():
        for i in range(0, len(T), bs):
            with torch.autocast(DEV, dtype=torch.float16, enabled=DEV == "cuda"):
                out.append(model(norm(T[i:i + bs])).argmax(1).cpu())
    return torch.cat(out).numpy() == y


def train(T, y, tr, C, size, epochs, seed, lr, lr_head=1e-3, bs=64):
    torch.manual_seed(seed)
    m = ViTClassifier(size, C).to(DEV)
    scaler = torch.amp.GradScaler(enabled=DEV == "cuda")
    groups = [dict(params=[p for n, p in m.named_parameters() if not n.startswith("head.")], lr=lr, weight_decay=0.05),
              dict(params=m.head.parameters(), lr=lr_head, weight_decay=1e-4)]
    opt = torch.optim.AdamW(groups)
    steps = epochs * ((len(tr) + bs - 1) // bs)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[lr, lr_head], total_steps=steps, pct_start=0.15)
    yt = torch.from_numpy(y).long().to(DEV); rng = np.random.default_rng(seed)
    for ep in range(epochs):
        m.train(); perm = rng.permutation(tr); t = time.time(); tot = 0
        for i in range(0, len(perm), bs):
            b = torch.from_numpy(perm[i:i + bs])
            xb = T[b].clone()
            flip = torch.rand(len(b)) < 0.5
            xb[flip] = xb[flip].flip(3)
            with torch.autocast(DEV, dtype=torch.float16, enabled=DEV == "cuda"):
                loss = F.cross_entropy(m(norm(xb)), yt[b.to(DEV)], label_smoothing=0.1)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sch.step(); tot += loss.item() * len(b)
            if (i // bs) % 50 == 0:
                print(f"   ep{ep} step{i // bs} loss={loss.item():.3f} {time.time() - t:.0f}s", flush=True)
        print(f"   ep{ep} loss={tot / len(perm):.3f} {time.time() - t:.0f}s", flush=True)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=128); ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--strength", default="medium"); ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--seeds", default="0"); ap.add_argument("--splits", default="random,group")
    ap.add_argument("--lr", type=float, default=5e-5)
    a = ap.parse_args()
    T, y, g, fresh, C = preload("cifar-aug", a.size, a.k, a.strength)
    print("loaded", tuple(T.shape), flush=True)
    tag = f"cifar-aug-{a.strength}-k{a.k}"
    for seed in map(int, a.seeds.split(",")):
        rng = np.random.default_rng(seed)
        sp = {"random": random_split(len(y), 0.2, rng), "group": group_split(g, 0.2, rng)}
        for s in a.splits.split(","):
            tr, te = sp[s]; t = time.time()
            m = train(T, y, tr, C, a.size, a.epochs, seed, a.lr)
            c = evaluate(m, T[te], y[te]); L = leaked_mask(g, tr, te)
            row = dict(dataset=tag, arch="clip_b32_vit", split=s, seed=seed, epochs=a.epochs, size=a.size, lr=a.lr,
                       acc=float(c.mean()), q=float(L.mean()), a_L=float(c[L].mean()) if L.any() else None,
                       a_U=float(c[~L].mean()) if (~L).any() else None, train_minutes=(time.time() - t) / 60,
                       fresh_acc=float(evaluate(m, fresh[0], fresh[1]).mean()))
            print(row, flush=True)
            path = os.path.join(RES, "finetune_vit.jsonl")
            rows = []
            if os.path.exists(path):
                with open(path) as f:
                    rows = [json.loads(line) for line in f if line.strip()]
            fields = ("dataset", "arch", "split", "seed", "epochs", "size", "lr")
            rows = [r for r in rows if any(r[key] != row[key] for key in fields)]
            with open(path + ".tmp", "w") as f:
                for result in rows + [row]:
                    f.write(json.dumps(result) + "\n")
            os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main()
