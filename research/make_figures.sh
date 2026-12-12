#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-python}"
out="${AUGLEAK_OUT:-output}"
export AUGLEAK_FIGDIR="$out/figs"
mkdir -p "$AUGLEAK_FIGDIR" "$out/tables"
"$PY" src/paper_tables.py "$out/tables"
"$PY" src/fig_inflation.py
"$PY" src/fig_paired.py "$AUGLEAK_FIGDIR/fig_paired.pdf"
"$PY" src/fig_replication.py "$AUGLEAK_FIGDIR/fig_replication.pdf"
