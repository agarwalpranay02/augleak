# Reproducing the GPU experiments

## Validation and test split experiment

After feature extraction run the following from the research folder. The output folder must contain the 30 replication arrays. The data root must have both leaf manifests and their SSCD and DINOv2 features in manifest order. Keep the raw brinjal photos outside leafB. No new model training is required. The full Windows launcher includes this step.

    python src/selection.py --root PATH_TO_GPU_FOLDER --out replication
    python src/selection_summary.py replication

For archived scores use python src/selection_summary.py results. Each of the three JSON files contains 30 panel and exposure combinations with 14 policies each. A policy filters only the validation gallery. Selection loss is the gap to the best candidate on separate test sources with the original gallery, averaged uniformly over tied validation winners. CIFAR images were used in an earlier analysis. These tests are exploratory. Leaf splits reuse sources. Thresholds are sensitivity checks. No setting is chosen by test score.


## New replication

For an existing prepared GPU folder on Windows, open a terminal in the extracted supplement or research directory. Run the launcher with the GPU directory as its first argument.

    run_replication.bat "PATH_TO_GPU_FOLDER"

It selects the Python environment inside that folder if present. Each invocation creates a fresh output directory. It leaves all archived scores unchanged. The three-model run used a 4 GB RTX 3050 laptop GPU, batches of 32 and about 27 minutes for feature extraction and scoring. Elapsed time depends on the machine. Allow extra time for file verification and the brinjal transfer test. To reproduce from scratch, complete the preparation below first. This requires the CIFAR JPEG mirror, the original manifest and source arrays, SSCD, the CLIP B/32 checkpoint and the DINOv2 ViT-S/14 hub model. For the field test retain Raw, the augmented-only leafB manifest and both corresponding feature arrays. To run the CIFAR study alone or resume in a known directory use the first two commands below.

    python src/replicate.py --root PATH_TO_GPU_FOLDER --out replication
    python src/check_panels.py --root PATH_TO_GPU_FOLDER --out replication
    python src/ridge_panels.py --out replication
    python src/field_transfer.py --root PATH_TO_GPU_FOLDER --out replication

The linear sensitivity run uses the saved panel arrays and fits a ridge classifier on unit-normalised embeddings with a free intercept. All three penalties are reported in results/ridge_panels.json. No penalty was selected for test accuracy.

Use an empty output folder if the images, feature code or weights have changed. The checker verifies decoded images, manifest alignment and all 420 aggregate panel counts using an independent vote implementation. Compare the resulting JSON files with their counterparts under results. Device details, runtimes and occasional numerical ties may differ. The check compares outputs to caches, so a fresh run is necessary to test feature extraction. To rebuild the new figure from archived results use the following command.

    python src/fig_replication.py fig_replication.pdf

## Original training and detection

Run commands from the research directory with Python 3.12. The saved paper tables can be regenerated without models or a GPU.

    python src/paper_tables.py output/tables

For the original experiments use a fresh working copy. Install the requirements and a CUDA-enabled PyTorch build compatible with your hardware. The supplied experiments used PyTorch 2.6.0+cu124. The Windows launcher sets up its environment and runs the extraction, detection and transformer training steps. On other platforms run the Python entry points directly.

    python gpu/prepare.py
    python gpu/run_all.py

For the published comparison place the ridge-gourd archive contents under leafA and only the brinjal Augmented folder under leafB. Keep the 850 originals in a separate Raw folder. Preserve all 13,600 files in the release. The source IDs and the expected order of the augmented-only runs are recorded in gpu/manifests. Rebuild features if the manifest changes. A fresh experiment directory prevents stale features or completion markers from an earlier dataset being reused.

    python src/paired_exposure.py
    python src/matched_pixels.py --root . --out results
    python src/gpu_recovery.py --root . --out results/gpu_recovery.json
    python src/brinjal_originals.py --raw Raw --manifest data/manifests/leafB.csv --features features --out results/brinjal_originals.json
    python src/paper_tables.py output/tables

SSCD and DINOv2 use 224-pixel inputs. The full fine-tuning experiment uses 224 pixels, weak and medium edits, three seeds and two split protocols. Detection on CIFAR uses 500 sources with 16 versions. Fine-tuning uses 2,000 sources with eight versions. The released arrays record one component ID per file. The GPU JSON files distinguish these populations from historical result files. The raw-query experiment searches the augmented gallery with each original photograph. Its per-query average precision has a different denominator from pooled all-pairs AP.

Ridge gourd comprises 9,000 files from 600 source photographs. Brinjal v2 comprises 850 originals and 12,750 variants and provides split assignments at original level. Both releases are CC BY 4.0. [Ridge gourd](https://doi.org/10.21227/469z-vm04) · [Brinjal v2](https://doi.org/10.17632/c39p3k87g2.2)
