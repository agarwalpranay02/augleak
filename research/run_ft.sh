#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}
"$PY" -u src/finetune.py --name cifar-aug --size 64 --k 8 --strength medium --epochs 4 --splits random,group --seeds 0 > ft_cifar_medium.log 2>&1
"$PY" -u src/finetune.py --name leafB --size 96 --epochs 3 --splits random,group --seeds 0 > ft_leafB.log 2>&1
"$PY" -u src/finetune.py --name cifar-aug --size 64 --k 8 --strength weak --epochs 4 --splits random,group --seeds 0 > ft_cifar_weak.log 2>&1

PY=${PY:-python}
"$PY" -u src/finetune.py --name cifar-aug --size 64 --k 8 --strength medium --epochs 4 --seeds 1,2 > ft2_cm.log 2>&1
"$PY" -u src/finetune.py --name cifar-aug --size 64 --k 8 --strength weak --epochs 4 --seeds 1,2 > ft2_cw.log 2>&1
"$PY" -u src/finetune.py --name leafB --size 96 --epochs 3 --seeds 1,2 > ft2_lb.log 2>&1
"$PY" -u src/finetune.py --name cifar-aug --size 64 --k 8 --strength medium --epochs 4 --seeds 0,1,2 --arch effnet_b0 > ft2_cm_eff.log 2>&1
