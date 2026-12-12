"""Frozen ImageNet backbones loaded from local timm weights (no network needed)."""
import os
import torch, timm
WEIGHTS = {
    "effnet_b0": ("efficientnet_b0", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "efficientnet_b0_ra-3dd342df.pth"),
    "densenet121": ("densenet121", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "densenet121_ra-50efcf5c.pth"),
    "mobilenetv3": ("mobilenetv3_large_100", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "mobilenetv3_large_100_ra-f55367f5.pth"),
    "effnetv2_b0": ("tf_efficientnetv2_b0", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "tf_efficientnetv2_b0-c7cc451f.pth"),
}
# CLIP ViT image towers trained on LAION-400M (open_clip). Weights are the official open_clip
# GitHub release files; the sha256 prefix is part of each file name and is checked on load.
CLIP = {
    "clip_b32": ("ViT-B-32-quickgelu", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "vit_b_32-quickgelu-laion400m_e32.pt", "46683a32"),
    "clip_b16": ("ViT-B-16", os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/" + "vit_b_16-laion400m_e32.pt", "55e67d44"),
}
CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)


class ClipImage(torch.nn.Module):
    """Image tower of a CLIP model; returns the (unnormalised) image embedding."""
    def __init__(self, m):
        super().__init__(); self.m = m
        self.mean, self.std = CLIP_MEAN, CLIP_STD

    def forward(self, x):
        return self.m.encode_image(x)


def _sha_ok(path, prefix):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest().startswith(prefix)


IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class Wrapped(torch.nn.Module):
    """A model that maps normalised images to an embedding, with its own normalisation."""
    def __init__(self, m, mean, std):
        super().__init__(); self.m = m; self.mean, self.std = mean, std

    def forward(self, x):
        return self.m(x)


def load(name):
    if name == "sscd":      # SSCD copy-detection descriptor (Pizzi et al., 2022), disc_mixup TorchScript model
        path = os.environ.get("AUGLEAK_WEIGHTS", "weights") + "/sscd_disc_mixup.torchscript.pt"
        return Wrapped(torch.jit.load(path, map_location="cpu"), IMAGENET_MEAN, IMAGENET_STD).eval()
    if name == "dinov2_s14":  # DINOv2 ViT-S/14 (Oquab et al., 2024), CLS embedding
        m = torch.hub.load("facebookresearch/dinov2", "dinov2_vits14")
        return Wrapped(m, IMAGENET_MEAN, IMAGENET_STD).eval()
    if name in CLIP:
        import open_clip
        arch, path, sha = CLIP[name]
        assert os.environ.get("AUGLEAK_SKIP_SHA") or _sha_ok(path, sha), f"checksum mismatch for {path}"
        m, _, _ = open_clip.create_model_and_transforms(arch, pretrained=path)
        return ClipImage(m).eval()
    arch, path = WEIGHTS[name]
    m = timm.create_model(arch, pretrained=False, num_classes=0)
    sd = torch.load(path, map_location="cpu")
    sd = {k: v for k, v in sd.items() if not k.startswith(("classifier.", "fc.", "head."))}
    missing, unexpected = m.load_state_dict(sd, strict=False)
    assert not missing, (name, missing[:5])
    return m.eval()
