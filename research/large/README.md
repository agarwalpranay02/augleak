# Full fine-tuning on a laptop GPU

We fine-tuned all twelve transformer blocks of a pretrained DINOv2 ViT-S/14 with a new classifier for each fit. The two protocols reuse the same Flowers and SVHN panels as the earlier compact transformer. These are additional comparisons on existing images. Pretraining, size, input resolution, training duration and optimizer settings all change together.

## What changes when copies enter validation?

Each trial chooses among epochs 1, 3 and 6 using a validation block with training copies and a different block with separate sources. The two choices are scored on the same untouched test images. We swap which block has copies and repeat. Tied winners contribute equal weight. The compact reference uses epochs 4, 8 and 12 from the earlier small transformer, excluding the mixer.

| Dataset | Model | Clean (%) | Exposed (%) | Lift | Cost | Low | High | Switch | Tie |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flowers | pretrained | 85.40 | 85.40 | 9.40 | 0.00 | -1.12 | 1.12 | 1 | 8 |
| flowers | small | 42.93 | 42.70 | 14.00 | 0.23 | -4.44 | 4.91 | 9 | 9 |
| svhn | pretrained | 38.85 | 38.90 | 2.93 | -0.05 | -0.16 | 0.06 | 0 | 1 |
| svhn | small | 11.52 | 11.29 | 2.02 | 0.23 | -0.52 | 0.97 | 8 | 7 |

Cost is clean-choice test accuracy minus exposed-choice test accuracy. Lift averages the validation difference across checkpoints. Low and High are pointwise 95% paired t limits over ten panel means. Switch counts disjoint winning sets over 20 directions and Tie counts directions with at least one validation tie. Interpret intervals spanning zero as inconclusive. A degenerate interval reports zero observed variation.

## Check the calculations

From this folder run the following with Python 3.12.

    python score.py

This command uses the aggregate counts and standard library only. To train from scratch in a fresh clone, first use the neighboring transfer directory to prepare the Flowers and SVHN archives and obtain their reference panels.

    cd ../transfer
    python download.py --fetch
    python transfer.py flowers svhn
    python train_patch.py flowers svhn
    cd ../large
    python large_vit.py
    python street_vit.py
    python score.py --extract
    python independent.py

Read the data terms in ../transfer/README.md before downloading. Install the corresponding PyTorch CUDA environment, Pillow, NumPy and SciPy and use the original DINOv2 code and pretrained weights. These runs used torch 2.6.0+cu124, torchvision 0.21.0+cu124 and a 4 GB RTX 3050 Laptop GPU. Use a trusted local copy of the upstream facebookresearch/dinov2 repository under the Torch Hub directory as facebookresearch_dinov2_main and the ViT-S/14 checkpoint as checkpoints/dinov2_vits14_pretrain.pth. You can supply --hub PATH_TO_HUB. The scripts verify the checkpoint SHA-256 before loading and use the local repository without a network call. The DINOv2 code and weight terms are available at https://github.com/facebookresearch/dinov2.

The two fine-tuning scripts require transfer.py from ../transfer and the original ordered panels. The public version includes aggregate counts only. The private reproduction archive includes the individual predictions for offline checking. It contains no training photographs or pretrained weights. The source checks verify matching panel hashes, finite losses and a nonzero attention-weight update in every block. Random seeds and software versions are recorded, although GPU training may vary across devices.
