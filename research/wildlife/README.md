# Capture events, signs and verification

Run offline in a fresh extraction of the supplement. From its root use python replay.py quick. For individual commands change to wildlife first and use the CPU environment from requirements.txt at the parent level.

    python evaluate.py choose
    python evaluate.py score
    python crosscheck.py
    python signversion.py score
    python corroborate.py
    python eventaudit.py
    python audit_extended.py
    python compare.py ../output/tables
    python workload.py ../output

The output folder must exist before running workload.py alone. The logs emitted by audit_extended.py include the maximum exact boundary probabilities. Full regeneration can take several minutes. Use a new extraction to repeat integrity verification after any script rewrites output files.

## How to read the results

The iWildCam protocol in DESIGN.md was fixed locally. It is not a public registration. The later subgroup comparisons, audit methods, traffic-sign version check and multiplicity analysis are exploratory. This is one investigation. An independently written calculation within it is not an independent replication.

- manifest.json records the source events, train and evaluation indices, frame and array hashes. A camera is a pair of location and sub-location identifiers, with -1 for an absent sub-location. Location-only controls use the first element. The selector uses a stable sort on event count after building blocks in sorted event order. The selected location order was checked against the tuple tie rule.
- The fit index is 27 times the fold plus 9 times the seed offset plus 3 times the arm number plus model number. Fit indices start at zero. Arms 0, 1 and 2 are the control, A and B. Models 0, 1 and 2 are ResNet, MobileNet and DINOv2. fitNNN.npz logits have axes epoch (4, 8), row (A, B, test, shift in blocks of 160, 160, 80 and 100) and category. Winners in choices.csv use IDs 0 to 2 at epoch 4 and 3 to 5 at epoch 8. Ties use uniform expected accuracy. Train times in timing.csv are seconds, memory in bytes. The 270 runs are fits, not independent test samples.
- outcomes.csv contains 30 fold and seed means per menu and domain. Cost is clean minus exposed test accuracy. Lift uses validation accuracy of each selected candidate set. Gap compares the signed clean A and B choices in arm 0. Absolute takes its magnitude within a seed and fold. Joint compares arm 0 with exposure on the same validation queries, changing both training and selection. The 100 shifted events recur. sourcecost.csv gives seed-level averages over arms. variation.json contains the event bootstrap, seeds, folds and deletion by sorted location.
- proxy.npy contains similarity scores for all 30 fold and arm combinations. eventaudit.csv and trials.csv contain audit costs. Main sign trials use the earlier tracks directory. signversion.csv uses only the larger release comparison. overlap.csv lists eight file pairs with identical original bytes. No raw media are stored. Do not infer that a physical animal or sign cannot recur across different source identifiers.

## Regenerating from providers

Use a fresh parallel source tree with the same sibling directories tracks and risk. For this directory copy the Python scripts, DESIGN.md and, if desired, the archived cohort and manifest to that new tree. Preserve exact file bytes. Start it without a fits folder or derived arrays. Keep the supplied results intact. Use a compatible CUDA installation with torch 2.6.0+cu124 and torchvision 0.21.0, Python 3.12.10, NumPy, Pillow, requests, and the dependencies of the upstream DINOv2 checkout. See ../tracks/README.md for WEIGHTS and HUB. Study scripts require a CUDA device with bfloat16 support. Outcomes may differ on another machine.

Review ASSETS.md before downloading. From the new wildlife directory run the following. The range reader requests only the ZIP index, training metadata and selected frames. A server must support exact byte ranges.

    python remote.py
    python inspect_meta.py
    python sample.py
    python pull.py
    python prepare.py
    python train270.py WEIGHTS --hub HUB
    python evaluate.py choose
    python evaluate.py score
    python crosscheck.py
    python eventaudit.py --pixels

The script checks for existing complete fits and resumes only under its recorded lock. No validation or test accuracy is computed by the training driver. For an independent test, retain the validation choices and their hash before running the scoring step. This is procedural separation, not cryptographic blinding.

For the larger GTSRB experiment create an input directory named DATA with files from the provider identified in ../tracks/README.md. Name the original GTSRB-Training_fixed.zip train_full.zip, the final test images Images_full.zip and the final test ground truth GT.zip. The following commands retrieve the final training archive, check the byte matches, exclude the whole affected track from use and compute new predictions. Preparation needs about 2 GB for a local array, in addition to the archives.

    python getsign.py
    python signversion.py prepare --base DATA
    python signversion.py fit --data WEIGHTS
    python signversion.py score

The original competition and final releases have different training hashes. The byte overlap check deliberately fails on a different match count or training track. The exact numbers in corroborate.py are regression checks for the archived predictions, not acceptance criteria for fresh fits.
