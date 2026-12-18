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
- **WAMIS is the slow link (round E2):** about half of all requests are reset at once, hammering
  got every request reset for minutes, and the success rate drifts (3.5 to 25 s per answered
  call). The puller now retries a reset within a second, pauses 1 s after each answer, and the
  round-1 scope is JJAS 2022 and 2024-2025 with KHNP gauges left out. Order: stage for the 40
  stations of `data/stage_stations.tsv` (15 small, 15 medium, 10 large, evenly spaced in area,
  all with a 관심 level), then gauge metadata, 2022-08 gauges (E0), held-out gauges.
- **Bulk alternatives checked:** data.go.kr's HRFCO "AI홍수예측 기초자료" files are 3 KB samples,
  not archives; the 434-station WAMIS stage list is never answered whole (over its size limit),
  so stage stations come from the threshold file (282 stations with a 관심 level, 248 in the Han
  basin).
- **ERA5** 2021-2025 JJAS pulled (615 UTC days, 8 min); the byte-range path matched a real
  netCDF reader on one day per year (max 9.4e-07 mm). **PARDIG NRT** Korea box hourly KST
  pulled in 46 s (stamps complete, 0 NaN, max 75.0 mm/h, the documented cap).
- **Second interruption (about 08:20 KST):** session handoff stopped the pulls. State at restart:
  IMERG about 310 of 372 days per product, stage hourly for the 40 stations done (360 files),
  gauge metadata 236 of 255. Restarted through `~/.local/bin/heavy`. GES DISC answered HTTP 500
  at restart, so IMERG now runs from `scripts/pull_imerg.sh`, which retries every 10 minutes.

## Round E2: Phase 2, step exp-review-1 (runs), 2026-12-18 afternoon

- **KMA key works** (owner, 2026-12-18). P1-5 check: `awsh var=RN` answers for 2016, 2021 and
  2025 hours (690-726 stations, ASOS included, about 0.2 s), with RN_HR1 and minute-count QC
  fields; QC rule written into plan.md before any scoring.
- **D1 done** with `pull/kma.py` / `scripts/pull_kma.sh` (12:47-14:16 KST, 1.5 h): station lists
  2021-2025, 20 ASOS months, all 610 JJAS days of `awsh` (14,640 hour calls), 16,533 calls on the
  day (stop at 19,000). About one request in five hangs with no answer, so the puller uses a 4 s
  timeout, quick retries and 6 requests in flight; no key in any log (scanned). ASOS rows of
  `awsh` match `kma_sfctm3` exactly (E0b, 1.28 M station-hours).
- **Truth set:** KMA ASOS + AWS (639 stations held-out, 651 in 2021-2023 after the 90% rule)
  replaces the WAMIS Han-basin first pass for E1, E2, E5, E6 and is the gauge contender in E3.
  540 of 639 stations report in 0.5 mm steps (tipping buckets) and stay out of the 0.1 mm/h row.
- **E0:** PARDIG NRT, IMERG Early and Final peak at lag 0 on 2022-08-07/11. ERA5 peaks at +2 h,
  but its curve is flat over the whole of August 2022 (lag 0 0.279, +1 0.281 outside the storm),
  unlike a clock error; kept at its documented convention, with a +1 h sensitivity row in E1
  (ranking unchanged: ERA5 CSI moves by at most 0.014).
- **E1 (H1 holds):** held-out 2024-2025, CSI at 1 mm/h PARDIG 0.548, IMERG Final 0.384,
  IMERG Early 0.326, ERA5 0.347; PARDIG minus Final +0.164 [0.150, 0.181]; at 10 mm/h 0.210 vs
  0.160, +0.050 [0.019, 0.084]. Same order in 2022 and in 2021-2023 (PARDIG vs ERA5). Ceiling
  (gauge pairs in one cell, 336 pairs): 0.66 at 1 mm/h, 0.49 at 10, 0.30 at 30.
- **E2 (H2 holds):** gauge hours >= 30 mm/h, held-out: median gauge/map ratio PARDIG 3.1, IMERG
  Final 4.7, Early 7.1, ERA5 19.0; floor (cell mean) 1.20, so excess 2.6 vs 3.9 / 5.9 / 15.8.
  3x3 max brings PARDIG to 2.0. PARDIG is dry overall: mean 0.216 vs gauges 0.294 mm/h held-out.
- **E3 (H4 false as registered):** 32 of 40 stations scored (8 lack stage; corrected in review E2-9), JJAS 2022 (stage for August only so far) and
  2024-2025; 90 crossings at small and medium stations, 94 at large main stems (Paldang-regulated
  잠수교, tidal 전류리, Imjin). H4's population, slow basins (median gauge lead at X = 10 mm per 3 h
  above 6 h, defined from gauges only): 8 stations, 24 events. Lead after delay at X = 10: gauges
  +7.8 h, IMERG Early +4.7 h, PARDIG +0.2 h (range -2.0 to +4.0 over the docs' 2-8 h delay);
  PARDIG minus Early -1.5 h, CI [-8.5, -0.5] (n 21). IMERG Early fires more (301 false alarms vs
  211); with triggers matched in frequency to the gauges (PARDIG X = 6.8, Early 9.4 for nominal 10)
  PARDIG +2.7 h, Early +5.2 h, difference -0.5 h, CI [-2.0, 1.5]. PARDIG's basin-mean 3-h totals
  run dry (its matched X is about 2/3 of nominal), consistent with its 0.74 overall mean ratio.
- **E4:** 4 samples (corrected in review E2-1), all on 2026-12-17/18 (PARDIG 5.4-7.0 h old, IMERG Early 4.9-5.5 h);
  sampler restarted (every 3 h).
- **E6:** FSS held-out, 10 mm/h at about 50 km (5 cells): PARDIG 0.49, Final 0.48, Early 0.33,
  ERA5 0.17; at 30 mm/h PARDIG 0.40, Final 0.08.
- **WAMIS:** one gauge never answers, which stalled the loop for hours; `hourly` now skips a
  station-month after its retries (picked up by the running loop). Its script now puts the 2022
  stage months before the rest of the 2022 gauges (takes effect at its next retry).
- **Compute (summed background job wall, conservative):** IMERG about 4.5 h, WAMIS about 8 h so
  far (still running, about 6 h left in its queue), KMA 1.5 h, ERA5 0.15 h, PARDIG and analysis
  about 0.3 h, probes 0.1 h: about 14.5 h of the 30 h cap; elapsed machine time 06:14-14:20.

## Round E2 review: Phase 2, step exp-review-1 (review and fixes), 2026-12-18

- **Review:** lenses method, repro, scope as subagents (no Workflow tool here), skeptics per kind.
  14 gaps after merging, 13 kept (2 high, 6 medium, 5 low), 1 refuted (forecast proposal stays a
  proposal). Record in `docs/reviews/E2/`, ledger E2-1 to E2-13.
- **E2-1 (high), fixed in code:** the four E4 samples were a poor delay estimate. E4b reads every
  live hour's publishing time from the servers: PARDIG NRT object `timeCreated`, IMERG Early file
  listing. 2026-10-29 to 12-17 (1,192 hours; a leading 150-hour batch created 1.4-7.7 days late,
  the tail of the 2026-10-22 backfill, reported apart): PARDIG median 5.4 h (p10-p90 3.0-7.2,
  max 10.9), IMERG Early 4.4 h (4.35-4.42); same hour, PARDIG 1.1 h later (median). Off-season.
  E3 now draws each event's delay from these lists inside its bootstrap, scores the gauge
  contender only where its basin has gauges (E2-6), fits matched triggers on 2022 and scores
  2024-2025 events.
- **E3 now (H4):** slow basins, all events, nominal X = 10: lead after delay gauges +7.5 h, IMERG
  Early +4.8 h, PARDIG +1.3 h (p90-p10 delay range -1.2 to +3.0); paired PARDIG minus Early after
  delay -2.2 h [-8.1, -0.1] (n 21): H4's second clause false as registered. Held-out only:
  -1.8 h [-4.0, +0.8] (n 14). Matched triggers, held-out: before delay +0.5 h [-1.0, 3.0], after
  +0.2 h [-2.5, 2.4] (n 16): the two maps see the same rise; IMERG Early's edge in the nominal
  rule comes from being wetter in basin means plus PARDIG's extra hour of delay. Brief criterion
  (b) holds narrowly (90 crossings at small and medium stations; slow-basin PARDIG median after
  delay +1.3 h, medium +0.6 h), but the promise's "hours to spare" for the river does not fit
  these numbers: the owner's call (promise change), asked in the report.
- **Other fixes:** E2 floor leave-one-out (1.31, IQR 1.08-2.02 held-out at 30 mm/h; PARDIG excess
  2.4 vs Final 3.6, Early 5.4, ERA5 14.5, same ranking); E5 as first-harmonic phase with a day
  bootstrap: H3 is inconclusive (PARDIG minus gauges +2.8 h, CI -4.7 to +7.9; profile correlation
  0.80 vs IMERG 0.48-0.59, ERA5 0.85); per-threshold counts (0.1 mm/h scores 99 fine-step stations;
  its gauge-pair ceiling has 2 usable pairs, not quotable); AUTO tables for every quoted number.
  Seoul case corrected in the brief (E2-2).
- **Scope:** WAMIS gauges parked; the running held-out gauge step is left to finish because the
  owner said to leave the loop running; at its next retry the script does only the 2022 stage
  months (E3 then freezes, E2-12). IMERG 2021/2023 and E2t closed (E2-11, E2-13).
- **H1 and H2 unchanged by the fixes** (E1 and E2 reran on committed code; run tag
  cpu-2026-12-18).
- **Compute (summed background job wall):** IMERG 4.5 h, WAMIS about 8.3 h (06:21-14:40, still
  running, about 2.5 h queued), KMA 1.5 h, E4b 0.3 h, ERA5 and PARDIG 0.2 h, analysis and reruns
  about 0.5 h, probes 0.1 h: about 15.4 h of 30 h; about 18 h when the WAMIS queue ends.
- **Next:** owner answers (river promise wording; forecast proposal; stop the WAMIS gauge step
  early?). Then round 2 (exp-review-2) only for what the answers need: E3 rerun with the 2022
  stage months (frozen otherwise), E4 sampler to 7 days as a cross-check of E4b. Then Phase 3
  draft, river section 300-400 words.

## 2026-12-18 afternoon: owner decisions, E3 frozen, E7, Phase 3 draft

- **Owner decisions** (verbatim in brief "Owner decisions"): separate post; river clause replaced;
  forecast comparison parked as its own post (notes.md); WAMIS gauge step stopped. Brief, plan,
  notes, ledger (E2-1, E2-10, E2-12) updated and reread together: the old river promise ("with
  hours to spare even after its publishing delay") no longer appears; H4 kept as registered with
  its outcome; the dropped title candidate 4 is marked. Schedule (owner): post 2026-12-28 09:00
  KST, landslide post 2026-12-25; target date in the brief.
- **WAMIS:** loop killed 14:51 KST (held-out gauge step at 105/255). Stage-only pull of 2022-06,
  -07, -09 for the 40 stations: 11.7 min. The 8 dropped stations have no stage before 2025 (the
  API answers "no data"), so 32 stations stay.
- **E3 rerun and frozen** (same code, run tag cpu-2026-12-18): slow class now 10 stations. Post
  reading, matched slow X = 10 (18 events): before delay gauges 6.0 h, PARDIG 5.5 h, IMERG Early
  6.0 h, PARDIG minus Early 0.0 h [-1.5, 1.0]; after delay 5.75 / 0.8 / 0.8 h, PARDIG minus Early
  -0.95 h [-2.4, 0.9] (its later publishing). All-years slow paired after delay -2.2 h
  [-3.8, -1.2]. The owner's "gauges lead by 6-7 h" measures as about 6 h on the held-out sample;
  the post says "about 6 h" (Gate B note).
- **E7 (new, ran):** PARDIG LR pulled for 2021-2023 (6 min). On the overlap, LR minus NRT CSI
  -0.024 at 1 mm/h [-0.031, -0.018], +0.004 at 10 mm/h [-0.017, 0.023]. Serves the third tip.
- **E0c (new):** the Seoul hour's fields for the post's map figure (74 gauges in the box).
- **Phase 3:** blog worktree `post/korea-rain-maps` from origin/main (local only, no upstream).
  Draft `_posts/2026-12-28-korea-rain-maps.md`, flow T3 with summary S6 (brief). Figures
  csi_by_intensity, seoul_map, heavy_ratio (light and dark). Code block run as written: 350,657
  frames in 2.1 s, 24.1 mm/h at the Dongjak cell for the hour ending 21:00. Cover candidates A
  (isometric cells and gauge tubes, paper), B (3x3 glass cells, mint), C (staff gauge, blueprint)
  on docs/figures/covers.png; A in the draft. Jekyll build OK, no horizontal scroll at 390 px.
- **Compute:** + stage pull 0.2 h, LR pull 0.1 h, E3/E7/E0c 0.2 h: about 15.9 h of 30 h (the
  WAMIS loop stopped early, so the earlier 18 h estimate did not happen).
- **Next:** draft review D3, then the cover loop (F readers), Phase 4.

## 2026-12-18 evening: reviews D3, D4, R5, cover loop F6-F8

- **D3** (draft round 1): the slow river class is circular (selected on the gauges' own lead), so
  the post reads the unselected matched small+medium set at X = 10: maps 5 h before the river,
  gauges 4 h, PARDIG and Early 0 h apart [-1, 1]; after delay 3.75 / 0.65 / 0.50 h. The owner's
  "gauges lead by 6-7 h" therefore measures about 4 h on this set (Gate B item, D3-1). E2b ran
  (3x3 maximum: POD at 10 mm/h 0.235 to 0.438, CSI 0.21 to 0.28). README written. E4 sampler
  stopped and closed.
- **D4** (draft round 2, facts + craft): no high gaps. Fixed: the heavy-cells sentence (3x3
  closes a bit over half of the gap; the rest is PARDIG reading heavy rain light), 3x3 false
  alarms, river hit rates and share warned after delay (gauges about 3 in 4, maps under half),
  PARDIG totals about a quarter low (new summary row: totals to IMERG Final), results.md post
  reading rewritten.
- **R5** (repo, fix mode): raw WAMIS/HRFCO probe responses and KMA spec copies removed from the
  tree (still in history: rewrite is the owner's call before going public); home paths stripped
  from two logs (also in history); run_all.sh's memory wrapper optional; known_issues.md written;
  summary.py skips failed E0b/E4 records, new test; provenance bullet (the reviewer reran every
  experiment but E4b from a clean HEAD copy: bit-identical); post snippet saved as
  scripts/post_snippet.py, timings 2.1, 5.4, 9.5, 5.9 s (post now "2 to 10 s over four runs").
- **Cover loop:** F6 (reader 1) found cover A drew the shortfall, not the headline; new candidate
  D (the same Seoul hour on PARDIG and IMERG Final, same scale and colours, gauges as caps) is now
  the cover; A, B, C stay on the contact sheet. F7 (reader 2): plain words for NRT/LR and inputs,
  "about a third" for 3.1x, an "In short" line before the river numbers, ending no longer claims
  the landslide ranking is proven. F8 (reader 3, dark mode): river numbers in one frame, plain 3x3 reason, 639 in the opening.
- **Compute:** + snippet runs and review reruns about 0.3 h: about 16.2 h of 30 h.
- **Pre-publish checklist** (blog-post style.md): no FINAL markers; verification words 12; no
  middots or em dashes; external links 200 (the repo link 404s until it goes public; the
  landslide post link resolves once its post merges 2026-12-25); every figure light and dark with
  finding-style alt text; code block run as written (scripts/post_snippet.py); preview checked in
  light, dark and phone width; date 2026-12-28 09:00 +0900 (merge must not precede it with a
  build that skips future posts: the owner merges on or after the date).
- **Blog PR:** not opened (no push allowed); branch local. Gate B report sent 2026-12-18 (Korean,
  to the coordinator); gate-b box stays open until the PR exists.
- **Trim:** deferred until the owner's Gate B decisions (cover, the "6-7 h" clause, history
  rewrite), since trim needs the final post text.

## 2026-12-18 late: Gate B decisions, trim

- **Owner at Gate B** (brief, "Owner decisions at Gate B"): river sentence "real-time gauges keep
  about 4 hours of warning; the maps give under an hour" in the post, brief, plan, README;
  ledger D3-1 and D4-8 closed; cover D is the post cover. Preview rebuilt and checked.
- **Trim** (branch `trim`, not merged; table in docs/trim.md at its first commit): 7 unlinked
  probe files deleted, 35 state and probe files archived under archive/research-post/, the QC
  rule copied into results.md, README "What's here" map. Verify: pytest 6 passed;
  check_secrets.sh rc 0; run_all.sh syntax and every puller's --help run; summary.py regenerates
  the TSVs and results.md with no diff; every README and results.md link and path exists.

## 2026-12-18 late: history rewrite

- `git filter-repo` (backup mirror kept outside the repo) removed `results/probe/access/wamis_*`,
  `spec_*.yml` and `hrfco_*` from every commit and replaced the absolute home path in two logs;
  all branches (master, trim) rewritten. `results/sha_map.tsv` maps the old `_meta.git_sha`
  values to the new commits.
- Full-history scan after the rewrite: 258 blobs, no removed path in any tree, KMA key 0 hits,
  Earthdata password 0 hits, `/home/` only in two generic template examples (`/home/someone`,
  `/home/...`), every commit authored and committed by bzantium (noreply), no trailers;
  check_secrets.sh rc 0 (only `token="anon"`); pytest 6 passed. No remote is configured.
