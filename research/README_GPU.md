# Reproducing the GPU experiments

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
