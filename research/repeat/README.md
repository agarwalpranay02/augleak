# Choosing between fine-tuned networks

Use Python 3.12 with NumPy and Matplotlib. From the research directory, run the following commands on an extracted working copy.

    python finalstudy/analyse.py
    python repeat/score.py
    python repeat/figures.py output

The scripts check plan, input manifest and training script hashes. Run 0 is in finalstudy/runs. Runs 1 and 2 are in repeat/runs1 and repeat/runs2. Each run contains both exposure assignments for ResNet-18, MobileNetV3-Small and DINOv2 ViT-S/14. A and B are matched by class. The common test set is never used to choose between models. The 36 fits include 12 in the initial comparison, followed by 24 additional fits. No images or weights are included. One laptop timer recorded a long interruption. Elapsed seconds are not exclusive GPU time.

In outcomes.csv filter for pool 3 and criterion accuracy. Average the two arms per run before averaging the three runs. The original Flowers estimate is 2.95 points. The repeats give 1.55 and 3.75. For brinjal the corresponding estimates are 0.00, −0.39 and −0.39. These comparisons reuse the same archives and are not independent replications. Alternative criteria and nine-checkpoint selections are sensitivity analyses.

## Repeat on a GPU

Use PyTorch 2.6, torchvision 0.21, Pillow and the dependencies of DINOv2. In the commands below, LEAF holds the brinjal v2 metadata.csv and Augmented directory. RAW holds the original class folders. DATA holds flower_photos.tgz, resnet18-f37072fd.pth and mobilenet_v3_small-047dcff4.pth. HUB holds facebookresearch_dinov2_main and checkpoints/dinov2_vits14_pretrain.pth. Use fresh output folders. Training results can vary across hardware.

    python finalstudy/architecture.py --leaf LEAF --raw RAW --data DATA --hub HUB --out new0
    python repeat/retrain.py --leaf LEAF --raw RAW --data DATA --hub HUB --repeat 1 --out new1
    python repeat/retrain.py --leaf LEAF --raw RAW --data DATA --hub HUB --repeat 2 --out new2

To analyse new fits, use a separate working copy and put each new folder in the corresponding run location above. Preserve the original evidence.
