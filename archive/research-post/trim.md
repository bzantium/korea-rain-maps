# Trim: what stays, moves, goes (before going public)

Post: `_posts/2026-12-28-korea-rain-maps.md` (final text after Gate B, 2026-12-18). Reference trace:
the post links the repo root and `#reproduce`; its numbers trace to `docs/results.md` AUTO tables
-> `results/*.tsv` -> `results/raw/cpu-2026-12-18/*.json` (and `results/raw/latency/` for E4) ->
`bench/*.py`; its figures to `analysis/plots.py`; its cover to `analysis/cover.py` (candidate D);
its code block to `scripts/post_snippet.py` -> `results/probe/post_snippet.txt`.

| path | files | size | decision | reason |
|---|---:|---:|---|---|
| analysis/, bench/, pull/ | 29 | 200K | keep | rerun every number and figure |
| scripts/ (run_all, pull_*, check_secrets, sample_latency, post_snippet) | 7 | 28K | keep | README Reproduce; E4 sampler (results.md E4); post code block |
| tests/ | 2 | 8K | keep | pipeline test |
| data/stage_stations.tsv | 1 | 4K | keep | E3 station list |
| results/*.tsv, results/README.md | 22 | 100K | keep | tables behind results.md |
| results/raw/ (cpu-2026-12-18, latency) | 25 | 380K | keep | raw behind every post number |
| results/probe/post_snippet.txt | 1 | 4K | keep | the post's code block output and timings |
| docs/results.md, docs/known_issues.md | 2 | 64K | keep | every number; known issues (README links) |
| docs/figures/ (post figures, covers A-D, contact sheet) | 11 | 1.7M | keep | post figures; owner: keep A-C in the repo docs |
| README.md, LICENSE, pyproject.toml, uv.lock | 4 | 560K | keep | |
| docs/brief, plan, ledger, journal, notes, phase, reviews/ | 18 | 132K | archive | research-post state; needed for a later update |
| spikes/ (p1-p3) | 3 | 12K | archive | Phase 0 probes the brief cites (P1-P3) |
| results/probe/ p1_pardig.json, p2_seoul_20220808.json, p3_imerg_hh.json, p3_imerg_timing.txt, p4_era5.txt, p5_latency.txt, access.md, kma_access.md, access/{datagokr,kma_awsh,kma_sfctm3,kma_stninf}.txt | 14 | 60K | archive | probe results the brief and notes cite (feasibility, access table) |
| results/probe/ p1_list_*.json (3), access/{hrfco_fake,hrfco_info,hrfco_root,kma_sfctm2}.txt (4) | 7 | 20K | delete | one-off listings and error bodies nothing links to |

Before: 145 tracked files, 3.3 MB. After: 138 tracked files (7 deleted, 35 moved under
`archive/research-post/`), about 3.3 MB. No large raw data is tracked (raw KMA, WAMIS, IMERG,
ERA5 and PARDIG stay in the ignored `.cache/`).

Moved text: the KMA QC rule (was only in plan.md) is copied into `docs/results.md`, which now
points there instead of plan.md.
