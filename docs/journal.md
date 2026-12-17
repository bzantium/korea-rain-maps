# Journal

## Round 0: Phase 0 and Phase 1, steps up to plan-review, 2026-12-18

- **Ran:** probes P1 (PARDIG NRT and LR metadata, Seoul cell), P2 (Seoul 2022-08-08), P3 (IMERG
  V07 half-hourly Early and Final by OPeNDAP), P4 (ARCO ERA5 raw files); access research for KMA,
  HRFCO and Seoul flood data; prior-work search.
- **Compute:** about 0.1 h wall (total 0.1 of a proposed 30 h)
- **Decisions:**
  - Repo created from research-repo's template at ~/project/korea-rain-maps; pipeline test
    passes (3 passed); `requires-python` raised to 3.12 because xarray 2026.12 needs it.
  - Main window JJAS 2021-2025 hourly: IMERG half-hourly over a full decade would be about
    175,000 requests per product (about a day each at the measured 2 s), the warm season holds
    almost all heavy rain, and 2021-2025 overlaps every product and the gauge API's easy range.
  - PARDIG LR (1999-2023) found in the bucket; kept as a repo check (E7) and one tip line, not a
    fifth body series, to keep side comparisons down.
  - The "2-3.5x point extremes" figure has no source the research could find (the paper even says
    PARDIG "retains the heaviest extremes" against radar). It becomes hypothesis H2, measured, and
    is not quoted as known.
  - Loaders reused from ~/project/korea-landslide-hazard (read only): PARDIG timeseries store
    reading, ERA5 byte-range reader with per-file header parsing, IMERG curl --netrc session;
    their lessons (UTC/KST day, hour-ending accumulation, latitude orientation) are fixed in
    plan.md before any run.
- **Next:** plan review (round P1), then Gate A.

## Round P1: Phase 1, step plan-review, 2026-12-18

- **Ran:** plan review P1 (method, promise, scope lenses; two skeptics). No compute.
- **Review:** 9 gaps kept (3 high, 2 medium, 4 low), 3 refuted. Decisions in
  `docs/reviews/P1/decisions.md`.
- **Decisions:**
  - Promise narrowed to free global maps; KMA radar one line; radar or GSMaP as contenders is a
    Gate A question.
  - E2 gets a gauge-pair floor; E3 pre-registered (trigger grid, 관심 crossing, gauges contender,
    latency range, dams separate, PARDIG vs IMERG Early rule); E1/E2 split by training years.
  - Owner (via coordinator): separate post with a merge fallback into the landslide post; the
    criterion and timing are in brief "One post or a series".
- **Next:** Gate A message; after approval, D1w/D2/D5 Han-basin first pass, then the
  separate-or-merge call.

## Round E2 start: Phase 2, step exp-review-1, 2026-12-18

- **Gate A approved** (owner via coordinator, 2026-12-18): all recommendations; motive approved;
  cap 30 h CPU wall, USD 0 cloud; forecast-section check once the KMA key arrives.
- **Pullers written:** `pull/imerg_hh.py` (resumable, one .npy per UTC day), `pull/wamis.py`
  (one month a call, paced, cached). Flood thresholds from data.go.kr 15172966
  (`FILE_000000007730366`, cached in .cache/thresholds). HydroBASINS level 12 (Asia) for
  upstream catchments, cached.
- **IMERG cost re-measured:** about 55-67 s per UTC day per product at 6 threads, and 12 threads
  is no faster (server-side pacing), so a full JJAS 2021-2025 pull would be about 20 h for both
  products, over the plan's 6-8 h. Decision: IMERG for 2024-2025 (held-out years, the headline)
  and 2022 (E0 and the Seoul case) only, about 372 days per product, Early and Final in parallel;
  2021 and 2023 only if the cap allows after round 1. E1 for 2021-2023 then compares PARDIG and
  ERA5 only. Also fixed: a 503 was being counted as a missing file (now only 404 is).
- **Interruption:** the PC restarted about 06:30 KST; background pulls died. The cache is
  written atomically per day, so they resume where they stopped.
