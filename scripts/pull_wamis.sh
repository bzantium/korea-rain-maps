#!/usr/bin/env bash
# Every WAMIS pull, in order, one call at a time. Cached and resumable: rerun after any stop.
# Round 1 scope (journal, round E2): JJAS 2022 and 2024-2025 only, KHNP gauges left out; WAMIS
# answers about one request in two and slows down under load, so stage comes first (E3 needs
# few calls), then gauges for E0, then the held-out years. With the KMA truth set in place (round
# E2), the 2022 stage months (more E3 events) come next and the rest of the 2022 gauges are
# dropped (review E2-10: no experiment reads WAMIS gauges).
set -euo pipefail
cd "$(dirname "$0")/.."
py() { uv run python pull/wamis.py "$@"; }
HELD=202406,202407,202408,202409,202506,202507,202508,202509
py info wl
WL=$(uv run python analysis/select_stage.py)
py hourly wl --codes "$WL" --months 202208,$HELD
py info rf
py hourly rf --months 202208
py hourly rf --months $HELD
py hourly wl --codes "$WL" --months 202206,202207,202209
