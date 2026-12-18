# Experiment plan

Period and matching, fixed before any run (so no choice is made after seeing scores):

- **Main window:** June to September (JJAS) 2021-2025, hourly, KST hours ending at :00
  (KMA's hourly total for hour H is H-1:00 to H:00 KST). Every product is summed to the same
  hour: PARDIG's four 15-min rates (:15, :30, :45, :00) x 0.25 h; IMERG's two half-hours; ERA5's
  `tp` valid at the hour end (the hour ending at t, see the landslide repo's off-by-one note).
- **Matching:** each gauge against the 0.1 deg cell that contains it (ERA5: the 0.25 deg cell).
  No interpolation, no gauge in any product's input (IMERG Final carries a monthly GPCC gauge
  adjustment; noted, not removed).
- **Uncertainty:** block bootstrap over days (1,000 resamples) for every headline difference.
- **Stations:** KMA ASOS + AWS with at least 90% of JJAS hours present. Before D1, one `awsh`
  call for a 2021 hour records history depth and QC fields; the QC rule is written from it
  (P1-5). Whole-millimetre gauges (Ministry, via WAMIS) never enter the 0.1 mm/h threshold or the
  gauge-pair floors.
- **P1-5 check (2026-12-18, before D1):** `awsh.php var=RN` answers for 2016-07-10 (690
  stations), 2021-07-01 (712) and 2025-08-08 (726), all stations per KST hour in about 0.2 s, so
  depth covers the window. Fields per station-hour: RE_SUM/RE_QCM (rain-detector minutes),
  RN_DAY, RN_HR1 (clock-hour total for the hour ending at TM, the value used), RN_60M_MAX and
  RN_15M_MAX (moving maxima) each with a QCM count of the steps used. ASOS sites (90, 108, ...)
  are in the same answer, so `awsh` is the one truth source; ASOS `kma_sfctm3` (RN, IR) is
  pulled too, as a cross-check of the ASOS rows.
- **QC rule (fixed before scoring, `analysis/kma.py`):** (1) RN_HR1 < 0 (-99) is missing;
  (2) RN_60M_QCM < 55 of 60 is missing (incomplete hour); (3) RN_HR1 > RN_60M_MAX + 0.5 is
  missing (inconsistent); (4) RN_HR1 > 150 mm is missing; (5) an hour >= 30 mm with no other
  station within 25 km at >= 3 mm in that hour or the hours either side is missing (isolated
  spike); (6) a station whose positive hours are almost all (>= 98%) multiples of 0.5 mm is
  `coarse` and stays out of the 0.1 mm/h threshold; (7) a station that moved more than 0.05 deg
  between the yearly `stn_inf` lists is dropped. Counts of each are reported with E1.
- **Years:** every E1/E2 number is reported for 2021-2023 (inside PARDIG's training years) and
  2024-2025 (held out); if they disagree, the held-out years carry the headline (P1-4).

| id | question (hypothesis) | serves | where | thread | setup | metric | repeats | est. h | status |
|---|---|---|---|---|---|---|---:|---:|---|
| E0 | Pipeline check: one storm day (2022-08-08) end to end for every product and 20 Seoul gauges | "Four rain maps, one ruler" (setup), case figure | repo | T0 | all loaders on one day; KST hour alignment checked by lagged correlation (peak must sit at lag 0 for every product) | lag of max correlation, per product | 1 | 0.5 | open |
| E1 | H1: PARDIG NRT detects Korean hourly rain better than IMERG Early and Final and ERA5 at 1 and 10 mm/h | "Does it see the rain?" (headline figure: CSI by threshold) | body | T1 | JJAS 2021-2025, all QC'd gauges, thresholds 0.1/1/4/10/20/30 mm/h | CSI, POD, FAR, frequency bias, ETS per product and threshold; bootstrap CI of PARDIG minus each; body figure draws 1/10/30 only | 1 | 1.0 | open |
| E1c | Ceiling: how well does one gauge predict another gauge inside the same 0.1 deg cell? | one sentence under the CSI figure ("a perfect 10 km map would score about X") | repo | T1 | AWS pairs sharing a cell, same metrics as E1 | CSI of gauge vs gauge | 1 | 0.2 | open |
| E2 | H2: beyond the point-vs-cell floor, PARDIG understates heavy hourly rain less than IMERG and ERA5 | "How hard is it raining?" (quantile figure + Seoul 2022-08-08 map) | body | T2 | gauge hours >= 10 and >= 30 mm/h; floor = the same ratio for a second gauge in the same 0.1 deg cell, and for the cell's gauge mean where 3+ gauges share it (P1-2); also the ratio conditioned on product hours >= 30 and the unconditional Q-Q of the 99th-99.99th percentiles; 3x3 neighbourhood max as the tip | median gauge/product ratio, its excess over the floor; Q-Q curve; ratio with 3x3 max | 1 | 0.6 | open |
| E2t | (closed, E2-13: the 3x3 max in E2 is the tip's number) Tip check: does a 3x3 neighbourhood max or a simple quantile mapping (fit 2021-2023, test 2024-2025) recover heavy-rain amounts? | "Tips" section, one line | repo | T2 | quantile mapping per product fitted on train years only | ratio and CSI@30 before and after | 1 | 0.3 | open |
| E3 | H4: which map sees a river rise coming, once its real latency is counted? (H4 false as registered; owner's new river clause: PARDIG and IMERG Early equal, PARDIG about an hour later, real-time gauges keep about 4 h of warning, the maps under an hour (Gate B); frozen after the 2022 stage months) | "Watching the river rise" (lead-time figure) | body | T3 | HRFCO-network hourly stage (WAMIS), 10-20 stations on small and medium Han basin streams with a 관심 level in data.go.kr 15172966; dam-regulated main-stem stations (below Paldang, Soyang, Chungju) reported separately; events = 관심 crossings in JJAS 2021-2025, counted per basin class before any scoring; basin-mean rain from each product and from the basin's gauges (a contender, latency 10-20 min) over the upstream catchment (HydroBASINS); pre-registered trigger grid X = 10/20/30 mm per 3 h, all reported (P1-3) | per event: hours from the trigger to the 관심 crossing and to rise onset, minus each source's latency taken as a range (docs and measured min-max); PARDIG lead minus IMERG Early lead with a bootstrap CI; hits and false alarms of "trigger then crossing within 12 h" | 1 | 2.0 | open |
| E4 | H5: what each map can give you, and when (latency and history) (closed 2026-12-18, review D3: superseded by E4b per-hour server delays; the sampler stopped, its 4 samples kept) | "When to use which" (latency table + tips) | body | T4 | PARDIG NRT newest frame and IMERG Early newest file sampled in pairs through Phase 2 (December, off-season, noted); ERA5 and IMERG Final newest files | paired age difference PARDIG minus Early, median and range; newest dates for ERA5 and Final | 7 days x 4/day | 0.1 | open |
| E5 | H3: diurnal and monthly error (does each map put the rain at the right hour of day and month?) | one sentence in "Does it see the rain?" | repo | T1 | E1 data grouped by KST hour and by month (JJAS only) | mean rate by hour, phase of the diurnal peak, monthly bias | 1 | 0.2 | open |
| E6 | FSS at 10 and 30 mm/h vs neighbourhood size (gauge fractions vs cell fractions in the same window) | one sentence: "at 30-50 km PARDIG becomes useful at 10 mm/h" | repo | T1 | windows 10-100 km, gauge-covered windows only | FSS per scale | 1 | 0.3 | open |
| E7 | PARDIG LR vs NRT over 2021-2023: which PARDIG to use for history | one tip line ("for history before 2016, LR scores X") | repo | T1 | E1 metrics, LR on its overlap years | CSI delta LR minus NRT | 1 | 0.2 | open |

Data pulls (compute is wall time, almost all of it network-bound, < 1.5 GB RAM, one at a time):

| pull | what | est. wall h |
|---|---|---:|
| D1 | KMA ASOS + AWS hourly, JJAS 2021-2025, KMA API Hub (`kma_sfctm3`, `awsh`, `stn_inf`); about 20,000 calls over 1-2 days | 2-4 (call limits) |
| D1w | WAMIS Han-basin rain gauges (KMA, Ministry, K-water), same window, keyless; a start before the KMA key and a second truth set for E3 | 2 (throttled) |
| D2 | PARDIG NRT gauge cells + basin cells, 2016-2025 timeseries store; LR overlap | 0.5 |
| D3 | IMERG V07 half-hourly Early and Final, Korea box, JJAS 2021-2025 (about 29,000 requests each at about 2 s, 6 threads) | 6-8 |
| D4 | ERA5 hourly `tp` by byte range (landslide repo's reader), 2021-2025 | 0.5 |
| D5 | HRFCO-network hourly stage via WAMIS (keyless, one month a call), chosen stations, JJAS 2021-2025; thresholds from data.go.kr 15172966 | 0.5 |
| D6 | HydroBASINS level 7-9 polygons for the chosen stations | 0.1 |

Compute total: analysis about 5.4 h + pulls about 12-16 h = about 17-21 h wall; with 30% for
follow-ups about 22-27 h. Proposed cap: this PC's CPU, 30 h of wall time for background jobs
(network-bound, under 1.5 GB RAM, one at a time), no paid cloud. GCP is not needed: the heaviest
pull (IMERG, D3) is bound by GES DISC's per-request time, which a cloud VM would not shorten.

Round 1 data status and decisions (2026-12-18, journal round E2):

- D1 done through `pull/kma.py` (`scripts/pull_kma.sh`): station lists 2021-2025, ASOS months
  (20 calls), `awsh` for all 610 JJAS days (14,640 hour calls, 4 threads; about one request in
  five hangs, so a 4 s timeout and quick retry). Daily call counter stops at 19,000.
- KMA ASOS + AWS is the truth set for E1, E2, E5, E6 and the gauge contender in E3 (KMA AWS is
  live within minutes). WAMIS Han-basin gauges stay a second truth set (`GAUGES=wamis`) once
  their held-out months land; they were the fallback while the key was pending.
- IMERG covers 2022 and 2024-2025 (journal round E2), so the 2021-2023 split scores PARDIG and
  ERA5 only.

Round E2 review decisions (docs/reviews/E2/decisions.md):

- IMERG stays at 2022 and 2024-2025; the optional 2021/2023 pull is closed (E2-11).
- E2t is closed; E2's 3x3 neighbourhood maximum is the tip's number (E2-13).
- E4b replaces E4's samples as the delay used in E3: every live hour's delay from the servers'
  timestamps (off-season only). E4's sampler keeps running as a cross-check.
- E3 is frozen after the 2022 stage months land (E2-12): no new stations, years or trigger rules.
- The WAMIS rain gauges are parked as a second truth set; no result uses them (E2-10).

Owner decisions (2026-12-18, brief "Owner decisions"): separate post; river clause of the
promise replaced (above); forecast comparison parked as its own post; WAMIS gauge pulls stopped,
only the 2022-06/07/09 stage months pulled, then E3 rerun once and frozen.
