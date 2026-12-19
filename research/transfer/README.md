# Source inputs and panel training

Operate in a disposable extraction from its root. DATA_ROOT contains data/manifests/cifar10.csv and yoongikim/cifar-10-images/ with the train and test folders as in https://github.com/YoongiKim/CIFAR-10-images. Match the exact JPEG mirror paths. For EuroSAT RGB v2 use https://zenodo.org/records/7711810. Put vit_b_32-quickgelu-laion400m_e32.pt (OpenCLIP LAION-400M) under DATA_ROOT/weights, and prepare the DINOv2 local Torch Hub checkout and checkpoint given in large/README.md. Use the original hardware settings for the closest numerical match.

    python src/replicate.py --root DATA_ROOT --out CIFAR_CACHE --models dinov2_s14 clip_b32
    python src/external.py --root DATA_ROOT --archive EuroSAT_RGB.zip --out EURO_CACHE --stage prepare
    python src/external.py --root DATA_ROOT --archive EuroSAT_RGB.zip --out EURO_CACHE --stage embed

Run CROSSOVER.md for CNN and frozen candidate fitting. For R+M set PYTHONPATH to the absolute src directory so transfer.py can import replicate. From the extracted root run the following, using separate output folders. download.py contains the upstream URLs and integrity checks for the five transfer archives and two torchvision weights. Supply original assets manually if an upstream URL changes.

    python transfer/download.py --fetch
    python transfer/transfer.py fashion digit svhn path flowers cifar euro --cifar DATA_ROOT --euro EURO_CACHE --out NEW_FROZEN
    python transfer/train_patch.py fashion digit svhn path flowers --frozen NEW_FROZEN --out NEW_PATCH

Use those directories in place of transfer/results and transfer/patch in a new copy, then follow RECOMPUTE.md. A planned archive that was not available is excluded from the reported results.

## Terms and limitations

Fashion-MNIST is MIT licensed, PathMNIST uses CC BY 4.0 and TensorFlow Flowers includes file-specific attribution in its LICENSE file. EuroSAT RGB contains modified Copernicus Sentinel data, subject to the Copernicus terms and the authors' repository licence. Check MNIST, SVHN, CIFAR-10, GTSRB, ETH-80, pretrained-weight and image-specific rights with the original providers. Brinjal v2 is distributed under CC BY 4.0. DINOv2 standard upstream release terms are at https://github.com/facebookresearch/dinov2. Software licences alone do not establish rights to training images, checkpoints or redistributed derivatives. No patient-level inference is supported by the small file-level PathMNIST analysis.
