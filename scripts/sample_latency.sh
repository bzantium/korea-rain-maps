#!/usr/bin/env bash
# E4: one live-latency sample every 3 hours while Phase 2 runs.
cd "$(dirname "$0")/../bench"
while true; do
  BENCH_OUT=../results/raw/latency uv run python e4_latency.py || true
  sleep 10800
done
