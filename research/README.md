# AugLeak experiments

[Reproduce the three-network comparison](repeat/) · [Study partial validation exposure](sensitivity/) · [Inspect all decisions](repeat/outcomes.csv)

The 320 panel fits and 36 architecture fits answer different questions. The panel comparisons change candidate pools. The additional fits compare three pretrained networks at epoch eight and retain both directions of every comparison. Results describe the sampled archives. Test data are reserved within each fit.

# AugLeak research code

This directory contains the public implementation, evaluation protocols and measurements for [AugLeak](https://augleak.vercel.app). Start with the saved results before downloading weights.

    python src/paper_tables.py output/tables
    python src/selection_summary.py results

Both commands use the Python standard library. The first produces eleven tables. The second checks validation winners, test loss and removal counts for 1,260 records. Run bash make_figures.sh with the plotting dependencies installed for the three figures. See [GPU experiments](README_GPU.md) for feature extraction and hardware requirements.

Run everything from this folder (`cd research`). The browser and API versions of the detector live in [`../apps/web/src/lib/engine`](../apps/web/src/lib/engine) and reproduce this code's results (see [`../apps/web/tests/parity.test.ts`](../apps/web/tests/parity.test.ts)).

See [the validation comparison](CROSSOVER.md) for training and evaluation across two datasets.

## Full transformer fine-tuning

[Reproduce the 40 DINOv2 ViT-S/14 runs](large/). All twelve blocks were updated. The model-selection comparison holds the test set fixed across choices and averages both directions within each of ten panels per dataset.

## Transfer across domains

[Explore the seven-dataset comparison](transfer/). The five fresh datasets include 73,200 source images. Selecting on exposed validation examples reduced test accuracy by 4.63 points on Fashion-MNIST and 5.56 points on MNIST for ten frozen-feature classifiers. Three other estimates were inconclusive. Compact transformers and mixers gave different results. The source-check simulation recovered all 140 clean winner sets using 26.5% of the possible checks under exact provenance. In a separate full review, one wrong membership label could change ties in 82 fits. At least one original winner always remained.

    python transfer/check_transfer.py transfer/summary

## Quick start: audit your own dataset

The dataset must have one folder per class (`data/<class>/*.jpg`).

```bash
pip install -r requirements.txt

# 1. find copies inside a release (links, detected groups, byte-identical files, label conflicts)
python augleak_cli.py scan data/ --alpha 1e-3 --out report/

# 2. audit an existing split: which test images have a copy in train?
python augleak_cli.py test data/train data/test --out report/
#    -> report/flagged.csv, report/clean_test.txt, report/report.md

# 3. make a group-aware split from the detected groups
python augleak_cli.py split data/ --test-frac 0.2 --out split/
```

Use `--alpha` to set a nominal threshold. Lower values generally link fewer files. A component can include unrelated sources or omit real siblings. Report the size of `clean_test.txt` and treat its contents as unflagged files that may still contain copies.

## How it works

Each image is compared with every other image of the same class in two pixel views:

1. **structure view**: a blurred grey thumbnail inside a centred disc, matched over flips, quarter-turns, rotations up to 45° and crops; it survives colour changes and filters such as CLAHE, thresholding or gamma;
2. **hash view**: a 64-bit DCT perceptual hash searched over the 8 flips and quarter-turns.

We standardise the scores at both endpoints and fit a Gumbel reference distribution to cross-class maxima. The detector combines tail scores with a Bonferroni correction. The CLI also links byte-identical files within class and flags label conflicts. A cross-class match can itself be a copy. Same-class backgrounds can create many false links, so a nominal threshold does not guarantee an error rate.

## Reproducing the benchmarks

Weights: put the timm ImageNet weights and the open_clip LAION-400M weights in `weights/` (or set `AUGLEAK_WEIGHTS`). The CLIP files are the official open_clip GitHub release assets `vit_b_32-quickgelu-laion400m_e32-46683a32.pt` and `vit_b_16-laion400m_e32-55e67d44.pt`, saved without the hash suffix; `src/backbones.py` checks the hash on load.

Foundation-model check: `AUGLEAK_SHORT=1 python src/exp_inflation.py --what cifar --backbone clip_b32 --seeds 3` and `python src/exp_detect.py --name cifaraug10-medium --methods inv,all --emb clip_b32` (also `weak`, `strong`); the audits pick up CLIP features automatically.



Raw datasets go inside this folder, one folder per dataset as named in `src/manifests.py` (symlinks are fine); timm weights under `weights/` (or set `AUGLEAK_WEIGHTS`). `run_extract.sh`, `run_detect.sh` and the other `run_*.sh` scripts run the experiments in order; set `PY` to choose the Python interpreter. Extracted features (about 600 MB) are not in the repository: `src/extract.py` rebuilds them.


```
src/manifests.py         build CSV manifests for every dataset
src/cifar_aug.py         generate CIFAR-Aug (deterministic)
src/extract.py           frozen MobileNetV3 / EfficientNet-B0 (timm ImageNet) and CLIP ViT-B/32 (open_clip, LAION-400M) features
src/exp_inflation.py     random vs group split, exposure, fresh-test accuracy
src/exp_exploit.py       accuracy vs similarity of the closest training sibling
src/exp_detect.py        sibling recovery against known groups
src/exp_protocol.py      evaluation protocols without metadata
src/exp_audit.py         PlantDoc / COVID-CXR / CIFAR-10 / brain MRI / Fruits-360 audits
src/exp_repeats.py       repeat shots of one object filed as different sources
src/finetune.py          end-to-end fine-tuning study
src/plantdoc_aug.py      PlantDoc-Aug: full-resolution controlled release
src/leaf_numbering.py    source-number distance of top-ranked leaf pairs
src/plantdoc_confirmed.py probes on the PlantDoc copies confirmed by eye
src/selection.py         validation filtering with separate test sources
src/selection_summary.py check policy records and compute selection loss
src/paper_tables.py      regenerate the eleven benchmark tables
```



Datasets: CIFAR-10 images (github.com/YoongiKim/CIFAR-10-images), PlantDoc (github.com/pratikkayal/PlantDoc-Dataset), COVID-19 image data collection (github.com/ieee8023/covid-chestxray-dataset), Brain Tumor Classification MRI (github.com/SartajBhuvaji/Brain-Tumor-Classification-DataSet), Fruits-360 (github.com/Horea94/Fruit-Images-Dataset, 15 classes), and the ridge-gourd and brinjal v2 datasets cited in README_GPU.md.

## Licence

See [`../LICENSE`](../LICENSE). Datasets keep their own licences.



## PlantDoc-Aug

    for s in weak medium strong; do for b in mobilenetv3 effnet_b0; do python src/plantdoc_aug.py --backbone $b --strength $s; done; done
    python src/make_plantdoc_aug.py
