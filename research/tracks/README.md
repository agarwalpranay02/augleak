# Model selection across traffic sign tracks

## Replay without downloads

Use an extracted copy with Python 3.12 and NumPy. Run these commands from the directory containing tracks. Use normal Python with assertions enabled. These commands regenerate the CSVs in that copy.

    python tracks/score.py
    python tracks/verify.py
    python tracks/checkpicks.py
    python tracks/classes.py
    python tracks/stability.py
    python tracks/dose.py
    python tracks/groupaudit.py
    python tracks/tables.py output/tables

PLAN.md records the local design. It was informed by earlier experiments on other datasets. There was no public registration. AUDIT.md covers the exploratory track audit. The partial replacements and per-class decomposition were designed after inspecting frozen-feature results. Independent human replication is a separate activity.

Each array in runs contains predicted class indices, not probabilities. The first 3 x 1698 columns are validation blocks in numeric order. The remaining 12630 are the official test frames. The index archive contains training class, track and frame IDs in info, and training followed by test labels in y. The loader checks the archive and source hashes. Preserve the original line endings of train.py, design.py and PLAN.md because scores are bound to those bytes. The fixed predictions are indexed by partition, rotation, density, rule and image. Network files are indexed by epoch position (2, 4 or 8) and image. Solver order per frozen encoder is 1-NN, 5-NN and ridge with 0.1, 1 and 10. R, M and D denote ResNet-18, MobileNetV3-Small and DINOv2 ViT-S/14.

choices.csv lists winners, lift, test accuracy and costs in percentage points. The sham column is the absolute difference between test scores of the two clean choices. The first and last columns use deterministic tie orders. The balanced columns use uniform class weights at test, selection or both. scores.csv contains individual accuracy records. partitions.csv averages the three rotations within each seed. In summary.csv the low and high columns are the observed extrema of these averages. The halfwidth column uses the t multiplier with 9 degrees of freedom for ten partition averages. This quantifies partition sampling on the fixed archive only. The planned interval concerns all6. Other pools are descriptive. Missing width means only a single partition.

classes.csv holds mean class costs and leave-one-class-out test reductions with decisions fixed. dose.csv is indexed by seed, rotation, clean comparator and target percentage. Its mcse column measures conditional simulation error within a comparison. In audits.csv order 0 uses the disagreement ranking and orders 1 to 32 are random. Each answer covers one track. No human responses enter these simulations.

stability.csv is a post hoc sensitivity analysis. It deletes each of the 283 tracks from each validation block separately. The changed column counts changes to the exact winner set and disjoint counts cases with no original winner remaining. In all6 the family_changed column counts changes between ridge and nearest neighbours. Selections use ordinary accuracy with the same fitted candidates. The 90 frozen and 18 fine-tuning block comparisons reuse the same images.

## New GPU run

Use a fresh extraction. Keep archived predictions separate. In a new working folder copy only the scripts, README and plan files into tracks, leaving tracks/runs absent. Use PyTorch 2.6.0 with CUDA 12.4, torchvision 0.21.0, NumPy, Pillow and the requirements of the local DINOv2 source. The reported runs used a 4 GB RTX 3050 Laptop GPU. Allow at least 4 GB of free disk space in addition to the model files and software. Different GPU kernels and package versions can change predictions.

Obtain the original data under the provider's terms. Cite Stallkamp et al., Neural Networks (2012), doi 10.1016/j.neunet.2012.02.016. See https://github.com/houbensebastian/GermanTrafficSignBenchmarks and the torchvision 0.21.0 GTSRB loader. Download from https://sid.erda.dk/public/archives/daaeac0d7ce1152aea9b61d9f1e19370/ into DATA and rename as follows.

    GTSRB-Training_fixed.zip     train.zip   513f3c79a4c5141765e10e952eaa2478
    GTSRB_Final_Test_Images.zip  Images.zip  c7e4e6327067d32654124b0fe9e82185
    GTSRB_Final_Test_GT.zip      GT.zip      fe31e9c9270bbcd7b84b7f21a9d9d9e5

The checksums are MD5. The training archive here has 26640 frames. Do not substitute the larger final training split. The supplement contains no source images or model weights.

Place the two PyTorch checkpoints resnet18-f37072fd.pth and mobilenet_v3_small-047dcff4.pth from https://download.pytorch.org/models/ in WEIGHTS. Put a reviewed local copy of https://github.com/facebookresearch/dinov2 in HUB/facebookresearch_dinov2_main and its official dinov2_vits14_pretrain.pth in HUB/checkpoints. The training script checks all three weight digests. Replace the uppercase placeholders with directory paths.

    python tracks/design.py DATA CACHE
    python tracks/train.py --cache CACHE --data WEIGHTS --hub HUB

Then run the offline commands above. The training script resumes completed files in the run directory. Use a different working copy for each additional training attempt. Keep environment records and report any divergence, even if the sign reverses. A rerun with this code tests reproducibility. An independent implementation of the analysis or a fresh cohort tests a different question.
