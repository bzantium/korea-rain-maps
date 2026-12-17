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
