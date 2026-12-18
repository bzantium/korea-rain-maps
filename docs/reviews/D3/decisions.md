# Review D3 (draft, round 1): merged gaps, verification and decisions

Lenses: facts, reader (blind), craft, scope (four fresh subagents, 2026-12-18). The skeptic step
was done by checking each high and medium gap against docs/results.md and the code (no Workflow
tool here); verdicts below. Raw lens outputs are summarized; every gap is in docs/ledger.md.

| id | lens | sev | kind | gap | verdict | action |
|---|---|---|---|---|---|---|
| D3-1 | facts, reader | high | text | River numbers came from the `slow` class, selected by the gauges' own lead on the same events (circular), and the 5.8 h / 0.8 / 0.8 table did not square with the -1.0 h paired line | confirmed (bench/e3_river.py SLOW) | post uses the unselected matched small+medium set (70 rises, 2024-2025): before delay maps 5 h, gauges 4 h, PARDIG minus Early 0 h [-1, 1]; after delay 3.8 / 0.7 / 0.5 h. Gauges "about 4 h", not 6-7 h: to the owner at Gate B (F5) |
| D3-2 | facts, reader | medium | experiment | 3x3 maximum called a fix with no cost measured; heavy ratio is gauge-picked (regression to the mean); on map-picked hours PARDIG reads high | confirmed | ran E2b: 3x3 max raises CSI at 10 mm/h 0.21 to 0.28 [+0.056, +0.077] and 30 mm/h, POD 0.24 to 0.44, bias 0.35 to 1.02; lowers CSI at 1 mm/h (0.55 to 0.46). Post: heavy-rain habit only; one sentence on gauge-picked vs map-picked hours |
| D3-3 | facts | medium | text | delays measured off-season and applied to summers; 150-hour backlog left out; "4-5 h" understates PARDIG's 5.4 h | confirmed | post says "outside the rainy season, so summer delays may differ"; table row "about five hours later"; the backlog stays in the repo (results.md E4b) |
| D3-4 | facts | medium | text | "small urban streams ... can't warn at all" has no support | confirmed | cut |
| D3-5 | facts, reader | medium | text | LR recommended for 1999-2015 but checked only on 2021-2023; weaker at 30 mm/h | confirmed | tip scoped: checked only on the overlap, NRT ahead in the heaviest hours, older years likely a little weaker; earlier-years check parked (notes.md) |
| D3-6 | reader | medium | scope | "same skill on every river on Earth" overreaches Korea-only evidence | confirmed | cut; ending says "the rain map to reach for wherever you can't read [a gauge]" |
| D3-7 | reader | medium | text | CSI in the description and units in the summary table before definitions; Seoul map lacks landmarks | partly | description in plain words; table rows reworded without ratios; map landmarks left (no outline data in the repo; the text names Dongjak and the band) |
| D3-8 | craft | medium | text | downpour and river sections read as critique; tip buried | confirmed | downpour section leads with the habit (new heading); river section states the three facts plainly |
| D3-9 | craft, scope | medium | text | number lists and verification in the story (2021-2023 check, FSS, per-map ratios in prose, monthly bias) | confirmed | cut to one "how it was measured" note; FSS and monthly bias left to the repo; ratios left to the figure |
| D3-10 | craft | medium | figure | cover A: every gauge tube towers, so the orange one is not the single difference; alt says Seoul | confirmed | A redrawn: only the Dongjak gauge is a tube, others are caps coloured by their reading; alt rewritten. Background stays paper (differs from both previous covers; the brief's dark slate would sit next to them) |
| D3-11 | scope | medium | scope | E4 latency sampler still scheduled though E4b replaced it | confirmed | sampler stopped; E4 closed in plan.md |
| D3-12 | scope | low | text | river section over budget; code output's self-check line | confirmed | river section rewritten shorter; self-check cut |
| D3-13 | craft | low | text | two role headings ("Reading PARDIG in practice", "What 639 gauges say") | confirmed | renamed |
| D3-14 | craft | low | code | closing link lacks #reproduce | confirmed | fixed |
