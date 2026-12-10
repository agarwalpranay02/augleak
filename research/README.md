# AugLeak research code

The research behind [augleak.vercel.app](https://augleak.vercel.app): the code and data recipes behind the paper **"Copies Across the Split: Pre-Augmented Datasets Silently Corrupt Test Accuracy, and How to Audit Them Without Metadata"**.

Many public image datasets ship every photograph together with rotated, flipped, recoloured and filtered copies, and do not record which files belong together. A random train/test split of such a release puts a copy of almost every test image in the training set. This repository contains:

- `augleak_cli.py`, a command-line auditor that finds hidden copies without metadata and produces a leak-aware evaluation;
- every experiment in the paper (CPU only, no GPU needed), with its results in `results/`;
- the scripts that turn those results into every figure, table and in-text number of the paper.

The paper itself is not in this repository yet; a link will be added when it is public.

Run everything from this folder (`cd research`). The browser and API versions of the detector live in [`../apps/web/src/lib/engine`](../apps/web/src/lib/engine) and reproduce this code's results (see [`../apps/web/tests/parity.test.ts`](../apps/web/tests/parity.test.ts)).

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

`--alpha` is the per-image false-link rate the detector is calibrated to (lower means fewer, surer links). Detected groups are a lower bound on the true grouping. Report the accuracy on `clean_test.txt` together with its size.

## How it works

Each image is compared with every other image of the same class in two pixel views:

1. **structure view**: a blurred grey thumbnail inside a centred disc, matched over flips, quarter-turns, rotations up to 45° and crops; it survives colour changes and filters such as CLAHE, thresholding or gamma;
2. **hash view**: a 64-bit DCT perceptual hash searched over the 8 flips and quarter-turns.

Scores are hubness-corrected (each image must single out the other) and turned into p-values against a null built from the class labels: an edited copy never changes class, so an image's best match in another class is an unrelated image. A Gumbel fit to those maxima gives p-values; views are combined by Bonferroni. Byte-identical files of the same class are always linked: hubness correction can otherwise hide verbatim copies inside a class whose images all look alike (we found this on a brain-MRI benchmark).

Calibration is best on releases with many classes. With only two or three classes, treat `--alpha` as a lower bound on the false-link rate.

## Reproducing the paper

Weights: put the timm ImageNet weights and the open_clip LAION-400M weights in `weights/` (or set `AUGLEAK_WEIGHTS`). The CLIP files are the official open_clip GitHub release assets `vit_b_32-quickgelu-laion400m_e32-46683a32.pt` and `vit_b_16-laion400m_e32-55e67d44.pt`, saved without the hash suffix; `src/backbones.py` checks the hash on load.

Foundation-model check: `AUGLEAK_SHORT=1 python src/exp_inflation.py --what cifar --backbone clip_b32 --seeds 3` and `python src/exp_detect.py --name cifaraug10-medium --methods inv,all --emb clip_b32` (also `weak`, `strong`); the audits pick up CLIP features automatically.

Audit judgements: `results/author_judgements_key.json` lists the top-ranked PlantDoc, brain-MRI, CIFAR-10 and COVID-CXR pairs and the lower-ranked controls in the order they were shown; `results/author_judgements_answers.json` holds the author's judgement of each (same / different / unsure), and the `*_manual.json` files carry these judgements in the form the scripts read. `python src/plantdoc_confirmed.py mobilenetv3 effnet_b0 clip_b32` scores the probes on the PlantDoc copies the author confirmed (`results/plantdoc_confirmed_probes.json`). For the leaf releases, `python src/leaf_numbering.py` measures how far apart, in each release's numbering, the source photographs of the top-ranked cross-source pairs are (`results/leaf_numbering.json`).


Raw datasets go inside this folder, one folder per dataset as named in `src/manifests.py` (symlinks are fine); timm weights under `weights/` (or set `AUGLEAK_WEIGHTS`). `run_extract.sh`, `run_detect.sh` and the other `run_*.sh` scripts run the experiments in order; set `PY` to choose the Python interpreter. Extracted features (about 600 MB) are not in the repository: `src/extract.py` rebuilds them.


```
src/manifests.py         build CSV manifests for every dataset
src/cifar_aug.py         generate CIFAR-Aug (deterministic)
src/extract.py           frozen MobileNetV3 / EfficientNet-B0 (timm ImageNet) and CLIP ViT-B/32 (open_clip, LAION-400M) features
src/exp_inflation.py     random vs group split, exposure, fresh-test accuracy      (Fig. 2, Tab. 3)
src/exp_exploit.py       accuracy vs similarity of the closest training sibling     (Fig. 3)
src/exp_detect.py        sibling recovery against known groups                     (Fig. 4, Tab. 1)
src/exp_protocol.py      evaluation protocols without metadata                     (Tab. 2)
src/exp_audit.py         PlantDoc / COVID-CXR / CIFAR-10 / brain MRI / Fruits-360 audits (Sec. 8, Tab. 10)
src/exp_repeats.py       repeat shots of one object filed as different sources
src/finetune.py          end-to-end fine-tuning study                              (App. F)
src/plantdoc_aug.py      PlantDoc-Aug: full-resolution controlled release           (Sec. 3)
src/leaf_numbering.py    source-number distance of top-ranked leaf pairs            (Sec. 7)
src/plantdoc_confirmed.py probes on the PlantDoc copies confirmed by eye           (Sec. 7)
src/rater_agreement.py   agreement between a second rater and the judging author
src/fig_*.py, src/make_numbers.py, src/make_numbers_fm.py   every figure, table and in-text number
```

`make_figures.sh` regenerates every figure (`output/figs/`), table (`output/tables/`) and in-text number (`output/numbers.tex`) from `results/`; every number in the paper comes from these files. `results/superseded/` keeps exploratory runs that the paper only mentions (the earlier three-class CIFAR-Aug subset, Appendix B).

Figures are drawn 5.5 in wide; set `AUGLEAK_COL2=6.5` for a 6.5 in text width. Judgements of candidate duplicate pairs are in `results/*_manual.json` and `results/author_judgements_*.json`.

Datasets: CIFAR-10 images (github.com/YoongiKim/CIFAR-10-images), PlantDoc (github.com/pratikkayal/PlantDoc-Dataset), COVID-19 image data collection (github.com/ieee8023/covid-chestxray-dataset), Brain Tumor Classification MRI (github.com/SartajBhuvaji/Brain-Tumor-Classification-DataSet), Fruits-360 (github.com/Horea94/Fruit-Images-Dataset, 15 classes), and two public leaf releases (named in the camera-ready version).

## Licence

See [`../LICENSE`](../LICENSE). Datasets keep their own licences.

## Second rater

A second rater judges the pairs in `results/author_judgements_key.json` without opening `results/author_judgements_answers.json`, saves answers in the same format, and runs `python src/rater_agreement.py their_answers.json`. The script prints raw agreement and Cohen's kappa and writes `output/rater2.tex`.

## PlantDoc-Aug

    for s in weak medium strong; do for b in mobilenetv3 effnet_b0; do python src/plantdoc_aug.py --backbone $b --strength $s; done; done
    python src/make_plantdoc_aug.py
