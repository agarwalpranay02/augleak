# External replication on EuroSAT RGB

This is a local extension to the AugLeak GPU study. It evaluates a new corpus with the original trained encoders. No training or additional datasets are required. No results are uploaded.

## Repeat the run on the prepared laptop

1. Extract the kit to a writable folder with around 1 GB of free space.
2. Keep the original Python 3.12 environment, SSCD and CLIP weights, cached DINOv2 repository and ViT-S/14 checkpoint in place.
3. From research, run RUN_EUROSAT.bat with the prepared data root as its first argument. If EuroSAT_RGB.zip is absent the script downloads it from the official Zenodo record. An existing archive is checked before use.
4. Read external_run/external_summary.json and the console verification results. If the process stops, correct the problem and rerun the same launcher. Verified feature caches are reused. Each new run writes only to the local workspace, with no modifications to the supplied image archives or weights.

## Check the public measurements on CPU

    python src/compare_panels.py

Python 3.12 and its standard library are sufficient for the comparison. The [CSV](../apps/web/public/benchmark-results.csv) has 72 mean accuracies, each pooled across 3,000 queries. See [the summary](results/eurosat/external_summary.json) for the paired margins, linear ridge and selection conditions. Use the full GPU run to regenerate the manifest and predictions locally. Those files are excluded from this release. Use batch size 32 with FP32 inference and float16 feature storage. Checkpoint versions, hardware and numeric precision may change individual predictions.

## Individual steps

The following PowerShell commands assume the original prepared laptop paths.

    $root = 'PATH_TO_PREPARED_FOLDER'
    $py = Join-Path $root '.venv\Scripts\python.exe'
    & $py src/external.py --root $root --stage prepare
    & $py src/external.py --root $root --stage embed
    & $py src/external.py --root $root --stage analyze
    & $py src/external_check.py --out external_run
    & $py src/external_verify_choice.py --out external_run
    & $py src/own_errors.py --out external_run --save external_run/own_eurosat.json
    & $py src/export_votes.py --out external_run --save external_run/predictions_eurosat.csv
    & $py src/verify_votes.py external_run eurosat
    & $py src/external_summary.py external_run --save external_run

The primary comparison is the change in the SSCD minus DINOv2 margin. A swing toward SSCD need not change the winner. See PROTOCOL.md for the fixed plan. The common-error decomposition and per-query diagnostic were added after the plan and are exploratory. The same project ran both studies. A new corpus does not constitute an independent research team or demonstrate geographic generalisation.

## Provenance

EuroSAT RGB by Patrick Helber, Benjamin Bischke, Andreas Dengel and Damian Borth. The archive contains Sentinel-2 imagery. See [Zenodo record 7711810](https://zenodo.org/records/7711810) and the [authors' licensing notes](https://github.com/phelber/EuroSAT#license) for the MIT licence and Copernicus Sentinel terms. No source images, checkpoints, or repository credentials are distributed with this package.

For a fresh environment use requirements.txt and an appropriate CUDA-enabled PyTorch distribution. The model files are external requirements. Store sscd_disc_mixup.torchscript.pt and vit_b_32-quickgelu-laion400m_e32.pt under weights in the prepared data root. Use the official cached facebookresearch_dinov2_main checkout with its dinov2_vits14_pretrain.pth checkpoint. The script records weight hashes. Use only trusted weights and code.
