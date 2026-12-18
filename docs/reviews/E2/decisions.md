# Review E2 (Phase 2, round 1 of experiments; run round 2): decisions

Lenses: method, repro, scope (subagents, prompts from workflows/review.js; the Workflow tool was
not available). 15 findings, merged to 14 (method's E3-latency and repro's E4-samples findings
are one gap). Skeptics on the 10 high and medium: 9 confirmed (one downgraded to low), 1 refuted.

| id | merged | decision |
|---|---|---|
| E2-1 | 0 | Done in code, verdict for the owner. E4b measures every live hour's delay from server timestamps (1,192 PARDIG hours after dropping a 150-hour leading batch; 1,345 IMERG Early hours). E3 resamples delays per event inside the bootstrap, reports the paired difference before delay, and fits matched triggers on 2022 hours and scores 2024-2025 events only. The promise's river clause is the owner's call (Gate-B-style question now, since it changes the promise). |
| E2-2 | 1 | Brief's P2 line corrected now (matched numbers); the post uses 136.5 / 24.1 / 39.7. |
| E2-3 | 2 | Done: leave-one-out cell mean, IQR, product ratios on the floor's own gauges; post ranks on raw ratios. |
| E2-4 | 3 | Done: first-harmonic phase with day-bootstrap CI and profile correlation; argmax kept for reference. |
| E2-5 | 4 (low) | Done in results.md text: 10 mm/h FSS read as a tie with IMERG Final. |
| E2-6 | 5 | Done: gauge contender scored only where its basin has gauges, with its own n. |
| E2-7 | 6 | Done: AUTO tables for E3 paired/matched/setup, ETS CIs, Q-Q, n_product_hours, monthly bias, E4b. |
| E2-8 | 7 (low) | Done: per-threshold station and station-hour counts, unordered pairs and pairs used, E0b wording. |
| E2-9 | 8 (low) | Done: E3 records dropped stations with reasons; journal corrected (32 of 40 scored). |
| E2-10 | 9 | Partly: the owner said to leave the WAMIS loop running, so the running held-out gauge step is not stopped; the script (read at each retry) now ends with the 2022 stage months and drops the 2022 gauge months; GAUGES=wamis parked in notes. The remaining cost is reported. |
| E2-11 | 11 (low) | Done: plan.md closes IMERG 2021/2023. |
| E2-12 | 12 | Accepted as a proposal: freeze E3 after the 2022 stage months; river section 300-400 words; depends on the owner's answer to E2-1. |
| E2-13 | 13 (low) | Done: E2t closed (the 3x3 max in E2 is the tip's number; no quantile mapping). |
| refuted | 10 | The forecast proposal stays a proposal for the owner (asked for at Gate A). |
