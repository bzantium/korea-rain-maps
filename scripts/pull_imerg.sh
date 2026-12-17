#!/usr/bin/env bash
# IMERG pulls with a retry loop: GES DISC returns HTTP 500 for whole stretches (seen 2026-12-18
# morning); the puller is resumable, so this simply tries again every 10 minutes.
cd "$(dirname "$0")/.."
YEARS="${YEARS:-2022,2024,2025}"
for p in final early; do
  until uv run python pull/imerg_hh.py --product $p --years "$YEARS" --threads 6; do
    echo "retry $p in 10 min"; sleep 600
  done
done
