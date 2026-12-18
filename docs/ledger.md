# Review ledger

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| P1-1 | plan | scope | high | body | "Better than the free alternatives" invites KMA radar and GSMaP, which the plan does not score | yes | promise narrowed to free global maps; radar one line; contenders asked at Gate A | done (brief, plan) |
| P1-2 | plan | experiment | high | body | E2's gauge-conditioned ratio is > 1 for any area product; no floor | yes | gauge-pair and cell-mean floor, product-conditioned ratio, Q-Q; H2 vs floor | done (plan E2, brief H2) |
| P1-3 | plan | experiment | high | body | E3 trigger unset, lead to peak, no gauge contender, no PARDIG vs IMERG Early rule, dam-regulated stations, no event count | yes | pre-registered X grid, lead to 관심 crossing and onset, gauges contender, latency range, dams separate, events counted, H4 rule | done (plan E3, brief H4) |
| P1-4 | plan | experiment | medium | repo | 2021-2023 sit in PARDIG's training years | yes | split 2021-23 / 2024-25; held-out carries the headline if they disagree | done (plan) |
| P1-5 | plan | scope | medium | repo | awsh depth and QC fields unknown; whole-mm gauges distort low thresholds | yes | first awsh call before D1; QC rule; whole-mm gauges excluded from 0.1 and E1c | done (plan D1) |
| P1-6 | plan | experiment | low | repo | H1 on raw CSI only | unverified | ETS next to CSI | done (plan E1) |
| P1-7 | plan | scope | low | body | six thresholds in the headline figure | unverified | draw 1/10/30 | done (plan E1) |
| P1-8 | plan | scope | low | repo | E5 MJJASO needs unbudgeted gauges | unverified | JJAS only | done (plan E5) |
| P1-9 | plan | experiment | low | repo | H5 only PARDIG vs IMERG Early can swap | unverified | paired age difference | done (plan E4, brief H5) |
| E2-1 | experiments | experiment | high | body | E3's after-delay leads, H4's verdict and merge criterion (b) rest on 4 one-night latency samples, a fixed delay in the CI and in-sample matched triggers; PARDIG and IMERG Early leads are equal before delay | yes | E4b per-hour delays from server timestamps; delay resampled in E3's bootstrap; before-delay paired difference; matched triggers fit on 2022, scored on 2024-2025; promise wording to the owner | done (owner 2026-12-18: river clause replaced by "PARDIG and IMERG Early see a river rise equally; PARDIG is published about an hour later; real-time gauges lead by 6-7 h"; E3 frozen) |
| E2-2 | experiments | text | medium | body | Seoul case "about 3x" mixes the press 141.5 and the box-max cell; same cell same hour is 136.5 / 24.1 (5.7x), 3x3 max 39.7 | yes | brief P2 corrected; post quotes the matched numbers | open (draft) |
| E2-3 | experiments | code | medium | repo | E2 cell-mean floor includes the scored gauge and another population; excess ranking equals raw ranking | yes | leave-one-out floor, IQR, ratios on the floor's gauges; rank on raw ratios | done |
| E2-4 | experiments | experiment | medium | repo | H3 diurnal argmax flips on flat two-peaked profiles | yes | first-harmonic phase with day-bootstrap CI, profile correlation | done |
| E2-5 | experiments | text | low | repo | E6 FSS at 10 mm/h is a tie with IMERG Final, no CI | unverified | read as a tie in results.md; regional claim only at 30 mm/h | done |
| E2-6 | experiments | code | medium | repo | E3 counts gaugeless stations as gauge misses | yes | gauge contender scored only where its basin has gauges, own n | done |
| E2-7 | experiments | code | medium | repo | numbers quoted in the journal (E3 paired CI, matched block, ETS CIs, Q-Q, n_product_hours) not in results.md | yes | AUTO tables added | done |
| E2-8 | experiments | code | low | repo | table counts mis-describe the 0.1 mm/h row, ordered pairs, E0b "exactly" | unverified | per-threshold counts, unordered pairs, reworded | done |
| E2-9 | experiments | text | low | repo | journal says 40 E3 stations; 32 scored | unverified | dropped stations recorded with reasons; journal corrected | done |
| E2-10 | experiments | scope | high | repo | WAMIS queue spends hours on gauge months no experiment reads | yes | owner said leave the loop running: queue trimmed for retries (2022 stage months last, 2022 gauges dropped), GAUGES=wamis parked; held-out gauge step left to finish | done (owner 2026-12-18: WAMIS gauge step stopped at 14:51 KST; only 2022 stage months pulled) |
| E2-11 | experiments | scope | low | repo | optional IMERG 2021/2023 pull still open in the journal | yes | closed in plan.md | done |
| E2-12 | experiments | scope | medium | body | river section 600 words for a hypothesis false as registered | yes | freeze E3 after 2022 stage months; 300-400 words; with the owner's answer on E2-1 | done (owner 2026-12-18; E3 frozen after the 2022 stage months; river section about 400 words in the draft) |
| E2-13 | experiments | scope | low | repo | E2t quantile mapping feeds no tip | unverified | closed; the 3x3 max in E2 is the tip's number | done |
| D3-1 | draft | text | high | body | river numbers from the slow class, selected on the gauges' own lead (circular); table and paired line disagreed | yes | post uses matched small+medium (unselected): maps 5 h, gauges 4 h before delay; 3.8/0.7/0.5 h after; gauges 'about 4 h' goes to the owner (promise said 6-7 h) | done (owner, Gate B: "about 4 hours ... under an hour") |
| D3-2 | draft | experiment | medium | body | 3x3 maximum called a fix with no cost; heavy ratio gauge-picked only | yes | E2b ran: CSI +0.07 at 10 mm/h, -0.09 at 1 mm/h; heavy-rain habit only; map-picked sentence | done |
| D3-3 | draft | text | medium | repo | delays off-season, backlog excluded, '4-5 h' understates PARDIG | yes | off-season clause in the post; 'about five hours later' | done |
| D3-4 | draft | text | medium | body | small urban streams claim unsupported | yes | cut | done |
| D3-5 | draft | text | medium | body | LR tip for 1999-2015 checked only on 2021-2023; weaker at 30 mm/h | yes | tip scoped; pre-2016 check parked | done |
| D3-6 | draft | scope | medium | body | 'same skill on every river on Earth' overreaches | yes | cut | done |
| D3-7 | draft | text | medium | body | CSI and ratios before definitions; map has no landmarks | partly | plain-word description and table; landmarks left (no outline data) | done (landmarks: low, Gate B) |
| D3-8 | draft | text | medium | body | downpour and river sections read as critique | yes | tip-first section and heading; river facts stated plainly | done |
| D3-9 | draft | text | medium | body | number lists and verification in the story | yes | one how-it-was-measured note; FSS, monthly bias, 2021-2023 check to the repo | done |
| D3-10 | draft | figure | medium | body | cover A has no single difference; alt says Seoul | yes | A redrawn with one tube; alt rewritten | done |
| D3-11 | draft | scope | medium | repo | E4 sampler still scheduled | yes | stopped; E4 closed | done |
| D3-12 | draft | text | low | body | river section over budget; self-check line | yes | trimmed | done |
| D3-13 | draft | text | low | body | two role headings | yes | renamed | done |
| D3-14 | draft | code | low | body | closing link lacks #reproduce | yes | fixed | done |
| D4-1 | draft | text | medium | body | heavy-cells sentence overstated (map-picked 0.72x, FAR 0.49) | yes | rewritten with the 3x3 share of the gap and 'reads heavy rain light' | done |
| D4-2 | draft | text | medium | body | 3x3 maximum adds false alarms at 10-30 mm/h too | yes | caveat in text and table | done |
| D4-3 | draft | text | medium | body | river: hit rates and share warned after delay hidden | yes | added | done |
| D4-4 | draft | text | medium | repo | results.md post reading named the slow class | yes | rewritten | done |
| D4-5 | draft | text | medium | body | PARDIG totals about 25% low, unsaid | yes | summary row and one sentence | done |
| D4-6 | draft | text | medium | body | brief wording 'river clause' in prose | yes | cut | done |
| D4-7 | draft | text | medium | body | CSI paragraph number list | yes | point first | done |
| D4-8 | draft | figure | medium | body | cover A draws the shortfall, not the promise | yes | cover loop and Gate B | done (cover D, owner, Gate B) |
| D4-9 | draft | text | low | body | four maps not named | yes | named | done |
| D4-10 | draft | text | low | body | ending leans to slogan | yes | plain | done |
