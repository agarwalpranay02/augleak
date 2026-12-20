# Assets and scope of redistribution

This is a map for reproduction and attribution. A listed software licence does not establish the status of the images used for training. The archive includes no upstream photographs, checkpoints or model source trees. It does not grant permission to redistribute third-party assets. Review the specific terms at the source before acquiring them. An unresolved entry is a disclosure of uncertainty.

## Data

| Input and attribution | Version and origin | Scope and terms |
| --- | --- | --- |
| Wildlife Conservation Society camera traps | [iWildCam 2022 training archive](https://lila.science/datasets/iwildcam-2022/), event annotations, hosted by LILA BC | [Community Data License Agreement](https://cdla.io/permissive-1-0/) linked for WCS images. Source identifiers, category codes and derived hashes only in manifests. No geographic coordinates or raw frames. Confirm metadata reuse before publication. |
| German Traffic Sign Recognition Benchmark, Stallkamp et al. | [SID competition training, final training, final test and ground truth](https://sid.erda.dk/public/archives/daaeac0d7ce1152aea9b61d9f1e19370/published-archive.html), 2011 competition and final distributions. File details in tracks/README.md and wildlife/README.md. | Match distribution-specific terms. Do not infer coverage of every mirror from a different release. Includes labels, tracks, identifiers, eight pairs of matching filenames and hashes. |
| ETH-80, Leibe and Schiele | [close128](https://datasets.d2.mpi-inf.mpg.de/eth80/eth80-cropped-close128.tgz) | No affirmative redistribution claim. Includes object identifiers, assignments and numerical outputs. |
| CIFAR-10, Krizhevsky, Nair and Hinton | [Original](https://www.cs.toronto.edu/~kriz/cifar.html), [JPEG mirror](https://github.com/YoongiKim/CIFAR-10-images) | Original image rights unresolved. Mirror paths and outcomes, without images. |
| EuroSAT, Helber et al. | [RGB v2, Zenodo 7711810](https://zenodo.org/records/7711810) | Contains modified Copernicus Sentinel data. Check Copernicus terms separately from the MIT repository licence. |
| Brinjal, Sharma et al. | [Mendeley Data v2](https://doi.org/10.17632/c39p3k87g2.2) | CC BY 4.0. Preserve attribution and indicate changes. Uses original photographs, source IDs and processed variants to define assignments. |
| TensorFlow Flowers | [TensorFlow team](https://www.tensorflow.org/datasets/catalog/tf_flowers), flower_photos.tgz | Individual attributions and licences in the upstream archive. |
| Fashion-MNIST, Xiao et al. | [Training files](https://github.com/zalandoresearch/fashion-mnist) | MIT repository licence. |
| MNIST, LeCun et al. | [CVDF mirror](https://storage.googleapis.com/cvdf-datasets/mnist/), training images and labels | Verify distribution and underlying image terms. |
| SVHN, Netzer et al. | [Cropped digits](https://ufldl.stanford.edu/housenumbers/), train_32x32.mat | Use under provider terms. No downstream image rights asserted. |
| PathMNIST, Yang et al. | [MedMNIST v2](https://zenodo.org/records/10519652), pathmnist.npz | CC BY 4.0 for this subset. File-level study, no patient identifiers or clinical use. |

Exact archive checks are in transfer/download.py, tracks/runs/source.json, wildlife/signversion.npz, wildlife/manifest.json and local experiment manifests. The order and splits of these studies differ from leaderboard tasks.

## Models and code

- [DINOv2](https://github.com/facebookresearch/dinov2) ViT-S/14, Oquab et al., standard pretrained model, Apache 2.0 upstream project. Checkpoint digest checked in tracks/train.py. The historical local Hub checkout commit was not recorded.
- [PyTorch vision models](https://pytorch.org/vision/stable/models.html), ResNet-18 and MobileNetV3-Small, torchvision 0.21.0, BSD project licences. Exact files resnet18-f37072fd.pth and mobilenet_v3_small-047dcff4.pth. ImageNet terms apply separately. No rights to underlying images conveyed.
- [OpenCLIP](https://github.com/mlfoundations/open_clip) ViT-B/32 quickgelu, LAION-400M e32. The MIT software licence does not establish rights to training images. Verify exact weight terms before reuse. No model files included.
- Python 3.12 (PSF), NumPy and SciPy (BSD), Matplotlib (Matplotlib licence), Pillow (HPND), torch and torchvision (BSD-style), requests (Apache 2.0), timm (Apache 2.0) and OpenCLIP (MIT) are installed separately. See [Python](https://www.python.org/), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/), [Matplotlib](https://matplotlib.org/), [Pillow](https://python-pillow.org/), [PyTorch](https://pytorch.org/), [requests](https://requests.readthedocs.io/) and [timm](https://github.com/huggingface/pytorch-image-models). CUDA 12.4 uses NVIDIA terms. The numerical replay needs only requirements.txt. Network utilities are optional for retrieving data.
- The project supplies scripts, historical plans, deterministic splits, assignments, numerical predictions, query traces, measurements, tables and plotting code for review. The root checksum file lists all included artifacts except itself. No general third-party redistribution permission is implied. The authors must settle publication licences for the derived records and the code separately.

## Additional capture events

Swanson et al. (2015), [Snapshot Serengeti](https://lila.science/datasets/snapshot-serengeti), DOI 10.1038/sdata.2015.26. LILA BC v2 metadata, seasons 1–3. [Community Data License Agreement, Permissive 1.0](https://cdla.io/permissive-1-0/). Selected species, dates, file identifiers and opaque site codes for reproducibility. No coordinates, source photographs, animal identities or pretrained weights are included.
