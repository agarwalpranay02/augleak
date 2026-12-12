#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}
"$PY" src/exp_detect.py --name leafA --methods exact,phash,phash_d4,inv,fused,sem,struct > logs_detect_leafA.txt 2>&1
"$PY" src/exp_detect.py --name leafB --methods exact,phash,phash_d4,inv,fused,sem,struct > logs_detect_leafB.txt 2>&1
for n in leafA leafB; do
  "$PY" src/exp_protocol.py --name $n --seeds 3 --views "struct;struct,sem" > logs_protocol_$n.txt 2>&1
  "$PY" src/exp_detect.py --name "$n" --methods hash,pix > "logs_pixel_$n.txt" 2>&1
done
