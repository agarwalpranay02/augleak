# Full fine-tuning follow-up

This directory is a companion to tracks. Work in a clean copy of the archive containing both directories. Read PLAN.md for the decisions made before the new runs. The earlier results were already known. This is a within-team sensitivity analysis on the same traffic-sign archive. It does not test an independent population.

## CPU replay

With Python 3.12 and NumPy, run from the parent of refit. Leave assertions on. Preserve the exact bytes of the plans, run drivers and shared training files. These commands overwrite regenerated analysis CSVs in your working copy.

    python refit/score.py
    python refit/check.py
    python refit/redraw.py
    python refit/tables.py output/tables

The score program checks the plans and code hashes, metadata, weights against the archived model identifiers, backbone and head update diagnostics, losses and prediction agreement. The check program reconstructs the validation target order from the number of tracks per class and compares independently computed candidate and selection metrics. It uses rational counts for ordinary accuracy, balanced accuracy and tied test scores.

The redraw analysis was added after the local plan. It computes conditional selection weights on the finite pool of available frames. It checks all 54 bivariate-law projections against univariate hypergeometric convolutions. It also checks 20 small examples against all 1,000 joint draws per example. The script runs on the CPU and may take several minutes.

## New training

First follow tracks/README.md to obtain the original data, build CACHE and prepare WEIGHTS and HUB. Retain the byte-identical index.npz, source.json and the original model reference files in tracks/runs. The training driver uses the earlier index and checks the cache by digest. In a fresh working copy without refit/runs, run

    python refit/run.py --data WEIGHTS --cache CACHE --hub HUB

Repeat the command to resume after a completed fit. A model interrupted before it saves must start its eight epochs again. The model initialisation, random permutations, optimiser and learning rates follow tracks/train.py. No validation or test output updates a model. Every model uses epoch eight. The transformer mask token is unused and frozen. The code checks gradients on all trainable backbone parameters in the final batch and records the maximum absolute change in the largest backbone tensor and the head weight.

Use run.py for reproduction. The historical run_initial.py is included only to authenticate two files. For the first seed, ResNet and MobileNet validation logits passed an exact float16 round trip. A guard stopped the first DINOv2 attempt before saving because conversion would lose information. It was repeated with the same seed, using float32 storage. The optimisation recipe was unchanged. Total fit times in timing.csv exclude this interrupted attempt and preprocessing.

## Interpreting the data

Array names include partition, training seed and network. Each NPZ contains training losses, update checks, weight digest, metadata, elapsed seconds and allocated GPU memory, 20,376 validation logit vectors and 33,006 predicted labels. Predictions are ordered by view, block, track and frame, followed by 12,630 test predictions. No training frame occurs in any of the four validation panels. No images, test logits or model weights are included.

The three validation blocks are the exposed block and two class-matched clean blocks. Each block has 283 signs. Panel labels initial, extra1, extra2 and extra3 refer to four disjoint sets of six remaining frames per sign. Pooled uses all 24. Each original sign occurs repeatedly across panels. R, M and D refer to ResNet-18, MobileNetV3-Small and DINOv2 ViT-S/14. Multiple letters denote a tie with equal weight.

- candidates.csv gives correct counts, validation accuracies, class-balanced scores, negative log likelihood and test accuracy.
- choices.csv gives the winning sets, exposed lead, each clean-versus-exposed disjoint indicator, lift, test scores, absolute clean gap and signed cost. Lead is in correct frames for accuracy, percentage points for balanced selection and nats for log loss. All test scoring uses ordinary accuracy. Class-balanced accuracy averages class recalls. Log loss uses uncalibrated logits.
- timing.csv records the completed fit diagnostics.
- redraw.csv gives the conditional selection weights and tie probabilities, as fractions, and expected test accuracy as a percentage. Timing, selections and repeated frame draws should not be treated as independent observations.
