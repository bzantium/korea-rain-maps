# Plan review P1, 2026-12-18

Three lenses (method, promise, scope) as subagents, merged by hand, two skeptic subagents
(experiment batch, scope batch). 12 candidate gaps; 2 merged pairs; 6 confirmed high/medium,
3 low kept, 3 refuted. Raw merged findings: `gaps_merged.json`; verdicts: `verdicts.json`.

| id | decision |
|---|---|
| P1-1 (scope, high, body) | Narrow promise and main question to free **global** rain maps (satellite, AI, reanalysis). One line in the opening and in "When to use which": inside Korea, KMA radar is the fine-grained live map; PARDIG's case is global, gap-free, 15-min, history to 2016 (LR 1999), one open bucket, CC BY. Adding radar or GSMaP as contenders goes to the owner as a Gate A question (radar uses the same KMA key; GSMaP needs a JAXA account). |
| P1-2 (experiment, high, body) | E2 gains a floor: same conditioning (gauge hour >= 30 mm/h) applied to a second gauge in the same 0.1 deg cell, and to the cell's gauge mean where 3+ gauges share it; plus the product-conditioned ratio and the unconditional Q-Q. H2 restated as "PARDIG's ratio over the gauge-pair floor". |
| P1-3 (experiment, high, body) | E3 pre-registered: trigger grid X in {10, 20, 30} mm per 3 h basin mean, all reported; lead to the first crossing of the station's 관심 level (data.go.kr 15172966) and to rise onset, not the peak; gauges (WAMIS/AWS basin mean, latency 10-20 min) as a contender; latency as a range (docs plus measured min-max); dam-regulated main-stem stations reported separately; events counted per basin class before scoring; H4 rule adds PARDIG lead minus IMERG Early lead with a bootstrap CI. |
| P1-4 (experiment, medium, repo) | E1/E2 reported for 2021-2023 and 2024-2025 separately; the held-out 2024-2025 split carries the headline number if they disagree; one training-years line by the headline figure. |
| P1-5 (scope, medium, repo) | Before D1: one `awsh` call for a 2021 hour to record depth and QC fields; QC rule written; whole-mm Ministry gauges kept out of the 0.1 mm/h threshold and E1c pairs. |
| P1-6 (experiment, low, repo) | ETS added next to CSI in results.md; ranking checked. |
| P1-7 (scope, low, body) | Body figure draws 1, 10, 30 mm/h; other thresholds in results.md. |
| P1-8 (scope, low, repo) | E5 stays in JJAS (no May/October gauge pull). |
| P1-9 (experiment, low, repo) | H5 restated: paired newest-frame age PARDIG NRT vs IMERG Early, median difference with range, sampled through Phase 2 (December, off-season, noted). |
| refuted | E7 close (LR and NRT overlap 2016-2023, the tip needs it), D1w conditional (fallback plus basin means), E2t quantile-mapping cut (the brief allows the tip; 0.3 h). |
