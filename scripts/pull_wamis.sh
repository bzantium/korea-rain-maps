#!/usr/bin/env bash
# Every WAMIS pull, in order, one call at a time. Cached and resumable: rerun after any stop.
# Round 1 scope (journal, round E2): JJAS 2022 and 2024-2025 only; WAMIS answers about one
# request in two, so the full five seasons would take most of a day.
set -euo pipefail
cd "$(dirname "$0")/.."
py() { uv run python pull/wamis.py "$@"; }
py info wl
py info rf
py hourly rf --months 202208
HELD=202406,202407,202408,202409,202506,202507,202508,202509
py hourly rf --months $HELD
WL=$(uv run python analysis/select_stage.py)
py hourly wl --codes "$WL" --months 202208,$HELD
py hourly rf --months 202206,202207,202209
py hourly wl --codes "$WL" --months 202206,202207,202209
