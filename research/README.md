# When Does Source Overlap Change Model Selection?

Experiment code, archived predictions and the Python CLI for AugLeak. All retained experiments use recorded assignments and class labels. The archive includes numerical measurements, plans, generators and checks. It excludes image archives, trained weights, personal notes and manuscript files.

## Adaptive verification

[Exact audit solver, proof examples and archived results](verification/) · [Interactive audit](https://augleak.vercel.app/paper/verification)

## Camera-trap studies

[Wildlife](wildlife/README.md) includes the iWildCam study and the traffic-sign release check. [Balanced](balanced/README.md) includes the Snapshot Serengeti study and the verification error experiment. The two predictions.zip archives contain logits and run records. Run python replay.py quick from this directory to verify and unpack both archives automatically. To run individual scoring scripts first use python unpack_predictions.py. The GPU runs additionally require the packages and weights described in the study directories. Consult [source terms](ASSETS.md) before downloading any images. Browser auditing and the research experiments are separate.

## Reproduce the analyses

Use Python 3.12 in a new environment, working from the extracted root. Use a separate fresh extraction for each mode. Keep assertions enabled and preserve original file bytes including line endings. The training manifests record exact SHA-256 digests. Quick mode verifies archived hashes, independently recalculates central comparisons and creates every article table and four statistical figures under output. 

    python -m pip install -r requirements.txt
    python replay.py quick

    python replay.py audit
    python replay.py full

Audit mode also recomputes the object outcomes, constrained audits, solver checks, gold-query simulations and sequential risk simulations. Full mode additionally runs the historical panel, architecture, track and sensitivity analyses. The new output tables use the recorded hardware timings. Running python risk/capacity.py separately replaces the synthetic benchmark timings with those on the current machine. Regeneration updates files, so checksums from the untouched archive will then differ. Use python replay.py render to regenerate displays in an already modified copy. No network or GPU is required to analyse the saved predictions.

## Data flow

- results/crossover stores 20 CIFAR-10 and EuroSAT panel records. Run the checks in CROSSOVER.md for training and an embedding-based alternative check. The primary CNN and frozen comparisons use the same panel files.
- transfer/results stores three pools per panel. Within this directory only, indices 0, 1 and 2 refer to arms A, B and the clean control. transfer/patch supplies compact checkpoint predictions. large covers the DINOv2 replication. Follow transfer/README.md and large/README.md.
- finalstudy/runs and repeat/runs1 and runs2 contain the larger three-network comparisons, twelve fits per run. These use two directions. sensitivity contains archived permutation means, switch radii and answer perturbation checks. review contains numerical diagnostic scripts including the matched audit ordering comparison and fixed-feature traffic sign diversity study.
- tracks and refit document the traffic-sign archive, layouts, training, scoring and exact frame sensitivity analysis. Read the local README and plan in each directory. To re-extract scaling predictions from the training cache run python review/scale.py --cache CACHE --data WEIGHTS. For the image-based report regeneration use python risk/risk.py CACHE/x112.npy. This checks the original tensor digest before computing similarities. Without that argument the replay uses the saved similarities.
- study and control are distinct ETH-80 protocols. The former has two directions per fold, the latter has three pools ordered 0, A, B. In each NPZ the logits are stored in evaluation order from the manifest, with checkpoints 8 and 16 on the first axis. study concatenates clean, exposed and test. control concatenates A, B and test. Choice tables are written before test outcomes are scored. The training loops check finite losses, gradients and change to the first convolution.
- quota contains exact integer audits, MILP and enumeration comparisons, neutral comparisons, fixed-cost audit simulations and a lookahead policy. risk contains a separate randomised procedure for one frozen recommendation and trusted verification. Read quota/README.md before applying these methods.

## Training from source images

Use separate writable copies for new runs. Keep the archived outcomes unchanged. The measured GPU environment used torch 2.6.0+cu124 and torchvision 0.21.0 on a 4 GB laptop RTX 3050. Install compatible CUDA builds and, where used, timm, open_clip_torch and the requirements of the reviewed upstream DINOv2 checkout. Preserve seeds and all results, including negative costs. New hardware or library versions can change optimisation, logits, ties and even choices. Exact regeneration of previous training is not promised.

For ETH-80 obtain the close128 archive from https://datasets.d2.mpi-inf.mpg.de/eth80/eth80-cropped-close128.tgz and the official checkpoint from https://download.pytorch.org/models/resnet18-f37072fd.pth. In a fresh working copy preserve the original runs directories elsewhere and use empty destinations. Compare the input digests with each archived manifest before scoring.

    python study/objects.py ETH_TGZ RESNET18_PTH study/runs
    python study/score_objects.py
    python control/control.py ETH_TGZ RESNET18_PTH control/runs
    python control/score_control.py

For brinjal v2 (https://doi.org/10.17632/c39p3k87g2.2), LEAF_ROOT includes metadata.csv and the referenced processed paths. RAW points to original class folders. DATA contains flower_photos.tgz, resnet18-f37072fd.pth and mobilenet_v3_small-047dcff4.pth. HUB contains facebookresearch_dinov2_main and checkpoints/dinov2_vits14_pretrain.pth. The prepared roots must correspond to the prescribed layout. Preserve the raw photographs.

    python finalstudy/architecture.py --leaf LEAF_ROOT --raw RAW --data DATA --hub HUB --out NEW_RUNS
    python repeat/retrain.py --leaf LEAF_ROOT --raw RAW --data DATA --hub HUB --repeat 1 --out NEW1
    python repeat/retrain.py --leaf LEAF_ROOT --raw RAW --data DATA --hub HUB --repeat 2 --out NEW2

In a new analysis copy use those directories as finalstudy/runs, repeat/runs1 and repeat/runs2 and execute finalstudy/analyse.py and repeat/score.py. Follow transfer/README.md for preparing CIFAR-10, EuroSAT and the other panels. Use the archive-specific source terms. The supplement grants no rights to the upstream data. A pre-existing plan may describe exploratory work that is outside the present article. No historical primary endpoint was silently relabelled as a new prospective test.
