#!/usr/bin/env bash
# Run every benchmark for one run tag, then rebuild the tables.
#   RUN_TAG=v5e-2026-12-01 bash scripts/run_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${RUN_TAG:?set RUN_TAG, e.g. <hardware>-<date>}"
export RUN_TAG
# No GIT_SHA export: the harness reads it from git itself and adds "-dirty" for uncommitted changes.
export BENCH_OUT="results/raw/$RUN_TAG"
# Optional memory-capped wrapper (e.g. HEAVY=~/.local/bin/heavy on the author's 8 GB machine).
HEAVY="${HEAVY:-}"
export GAUGES="${GAUGES:-kma}" BENCH_ENV="GAUGES"
mkdir -p "$BENCH_OUT"
# One process per workload, so a crash or a warm cache in one can't affect the next.
for b in bench/e0_alignment.py bench/e0b_asos_check.py bench/e0c_seoul_map.py bench/e1_detection.py bench/e2_heavy.py bench/e2b_nbhd.py bench/e4b_delay.py bench/e3_river.py bench/e6_fss.py bench/e7_lr_vs_nrt.py; do
  name="$(basename "$b" .py)"
  echo "== $b"
  if ! (cd bench && BENCH_OUT="../$BENCH_OUT" $HEAVY uv run python "$name.py") 2>&1 | tee "$BENCH_OUT/$name.log"; then
    # A crash (OOM, segfault, uncaught error) still leaves a result, so the dead end is kept.
    echo "FAILED: $b (log in $BENCH_OUT/$name.log)"
    (cd bench && BENCH_OUT="../$BENCH_OUT" uv run python -c "import harness; harness.failed('${name}_crash', 'process exited non-zero; see ${name}.log', {'script': '$b'})")
  fi
done
uv run python analysis/summary.py "$BENCH_OUT" results/raw/latency
