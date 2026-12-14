# Validation exposure across seven image collections

If an edited validation image appears in training, would a different model win? We fit each candidate once per arm, change which validation block selects the winner, then compare the choices on the same source-disjoint test block. We swap which block has training copies and average the two directions before calculating intervals.

## Results

Cost is clean-choice test accuracy minus exposed-choice test accuracy in percentage points. Lift averages the change in validation accuracy across ten classifiers built on frozen ResNet-18 and MobileNetV3-Small features. Patch is a separate comparison across checkpoints of two small models trained from scratch.

| Dataset | Lift | Cost | 95% interval | Adjusted p | Patch cost |
|---|---:|---:|---:|---:|---:|
| Fashion-MNIST | 8.11 | 4.63 | 2.57 to 6.68 | 0.003 | 0.62 |
| MNIST | 5.15 | 5.56 | 3.12 to 7.99 | 0.003 | 0.00 |
| SVHN | 17.06 | 6.38 | −2.70 to 15.45 | 0.440 | 0.08 |
| PathMNIST | 4.57 | 1.19 | −0.79 to 3.18 | 0.440 | 0.25 |
| TensorFlow Flowers | 12.18 | 1.72 | −1.08 to 4.52 | 0.440 | 3.43 |

The two-sided t intervals are pointwise over ten panel means. Holm correction covers five frozen-pool tests. The last three intervals span zero. These comparisons are interventions within archived images. Distinct files can still share people, scenes, plants or tissue slides. PathMNIST here evaluates file sampling only. No conclusions about clinical performance follow.

On the earlier CIFAR-10 and EuroSAT panels the two new encoders yield 16.15 and 2.10 points respectively. These are additional comparisons on the same panels. The earlier 9.61 and 0.25 results used DINOv2 and CLIP.

## Check results without a GPU

Run from this directory with Python 3.12. The first command uses only the standard library.

    python check_transfer.py summary
    python transfer_tables.py summary regenerated

The first check independently computes winner sets, exact tie averages, validation lifts, pointwise intervals and Holm adjustments from 3,540 aggregate count rows. The second regenerates four tables. Each count row gives one candidate's correct counts for equally sized validation blocks A, B, test T and two complementary mixtures. Arm 0 exposes A, arm 1 exposes B, arm 2 is a control with neither exposed. The patch fits use arms 0 and 1. Summary columns include partial exposure cost, disjoint winner sets, any ties, and the absolute A/B test gap under the control. Missing controls are blank.

## Train from scratch

Use a new extraction or clone. Install the CUDA build of PyTorch 2.6.0 and torchvision 0.21.0 for your hardware plus NumPy, SciPy and Pillow. Reference environment used CUDA 12.4, NumPy 2.5.4, SciPy 1.18.1 and Pillow 13.0.0. The RTX 3050 Laptop GPU had 4 GB. Keep the two plans and Python sources unchanged for the hash checks. Floating-point behavior may vary across environments.

Read the terms at the data sources below before downloading. Run the following in PowerShell. Downloading is optional for the aggregate verification. The retrieval script checks archive digests and never installs software.

    python download.py --fetch
    python transfer.py fashion digit svhn path flowers
    python train_patch.py fashion digit svhn path flowers
    python analyze_transfer.py fashion digit svhn path flowers --out rerun_fresh
    python check_transfer.py rerun_fresh

In an archive containing saved individual predictions, use RUN_FRESH.bat to train in separate directories. Move or preserve the recorded results before trying any other new fit. Existing panels with matching metadata are skipped. To repeat the earlier panel comparison, place replicate.py and cifar_aug.py on PYTHONPATH from the adjacent research src directory. Provide the original CIFAR root containing data/manifests/cifar10.csv and image files, plus the EuroSAT run directory containing images_0.npy through images_9.npy. See the parent research instructions for preparing these two archives.

    $env:PYTHONPATH = (Resolve-Path ../src).Path
    python transfer.py cifar euro --cifar PATH_TO_CIFAR_ROOT --euro PATH_TO_EURO_RUN
    python analyze_transfer.py fashion digit svhn path flowers cifar euro --out rerun_all
    python check_transfer.py rerun_all

With both sets of individual prediction records available, certificate.py and stress.py write two CSVs to summary. Run on a working copy. The public release includes aggregate counts and summaries only. The scripts also support offline verification in the separate research archive.

## Checking only the records that matter

A source check indicates whether a labelled validation record has a sibling in training. For each surviving pair, compare their gap in correct counts among checked clean records with the number of unchecked records favoring the trailing model. A strictly larger gap eliminates the trailing model. Stop once all remaining leaders agree on the correctness of each unchecked record and every other candidate is eliminated. The greedy order checks the record that splits the most surviving pairs. It uses no test labels or hidden membership bits when choosing a query.

With exact simulated checks the rule recovered every complete winner set in 140 fits after 6,527 of 24,600 possible lookups. The random control uses 32 permutations. Pruned uses 16 with identical elimination and random informative queries. This exploratory simulation counts lookups across fits, including repeated images in opposite arms. With all records checked, 1,267 of 24,600 single membership flips changed the winner set. A unique winner could be joined by another candidate in 45 fits. Existing ties could change in another 37. All 58 remaining fits were stable. No single flip displaced every original winner because adding or removing one record changes each pairwise count margin by at most one. A tie can still affect test accuracy. This result does not cover errors during early stopping. The guarantee requires correct source checks. It does not certify performance or establish agreement between human readers.

## Sources and scope

- [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist), MIT repository licence, and [MNIST](https://www.tensorflow.org/datasets/catalog/mnist).
- [SVHN](https://ufldl.stanford.edu/housenumbers/) cropped training digits for research.
- [PathMNIST](https://zenodo.org/records/10519652), CC BY 4.0. Cite Yang et al., Scientific Data 10, 41 (2023).
- [TensorFlow Flowers](https://www.tensorflow.org/datasets/catalog/tf_flowers), see the included attribution file for each photograph.
- [Torchvision models](https://pytorch.org/vision/stable/models.html), ResNet-18 and MobileNetV3-Small. Check the underlying weight and source terms.

KMNIST was listed as conditional on availability. Its original download failed and no results are attributed to it. No images, model weights or personally identifying information are required for the aggregate checks.
