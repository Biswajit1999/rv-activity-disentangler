#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 3 || $# -gt 4 || ( $# -eq 4 && "$4" != "--download" ) ]]; then
  echo "usage: bash run_suite.sh HD_CACHE TAU_CACHE OUTPUT_DIR [--download]" >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
mkdir -p "$1" "$2" "$3"
hd=$(cd "$1" && pwd)
tau=$(cd "$2" && pwd)
cd "$3"
cp "$here/../neid-comb-upgrade-2024/manifest.csv" hd.csv
cp "$here/../neid-comb-replication/maintenance_manifest.csv" tau.csv
for sample in hd_pre hd_post tau_pre tau_post tau25 modified; do
  cp "$here/$sample.csv" .
done
download=()
if [[ $# -eq 4 ]]; then download=(--download); fi
export OPENBLAS_NUM_THREADS=1
for sample in hd tau hd_pre hd_post tau_pre tau_post tau25 modified; do
  cache="$tau"
  if [[ $sample == hd* ]]; then cache="$hd"; fi
  flags=()
  if [[ $sample == modified ]]; then flags+=(--allow-modified); fi
  python "$here/swap.py" "$sample.csv" "$cache" "$sample.json" "${download[@]}" "${flags[@]}"
done
python "$here/summarize.py" "$repo" "$hd" "$tau"
