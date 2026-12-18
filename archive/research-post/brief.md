# Brief

- **Topic:** How well do Google DeepMind's AI rain maps (PARDIG, built on SatWeave) see Korean
  rain? Checked hour by hour against about 600 KMA gauges, next to NASA IMERG and ERA5, and
  applied to river rises from the Han River Flood Control Office. Owner approved 2026-12-18.
- **Environment:** this PC (WSL2, 12 threads, about 3 GB RAM free; one heavy process at a time),
  anonymous GCS reads (PARDIG, SatWeave, ARCO ERA5), NASA Earthdata via `curl --netrc` (OPeNDAP),
  KMA and HRFCO keys pending (see "Data access"). GCP credit (project bzantium) only if CPU is
  not enough, by proposal.
- **Reader:** developers and data people in or around Korea who need rainfall data (hydrology,
  mobility, insurance, agriculture, disaster apps) and have heard of Google's new open AI weather
  datasets but not used them; they know what a rain map is, not what CSI is.
- **Promise (E1-E3 round 1; river clause changed by the owner 2026-12-18 and again at Gate B):** among the free
  global rain maps (satellite, AI, reanalysis), Google DeepMind's PARDIG sees Korean hourly rain
  best at the intensities that matter, including the years it was not trained on; for a river
  rise, PARDIG and IMERG Early see it equally, PARDIG is published about an hour later, and
  real-time gauges keep about 4 hours of warning while the maps give under an hour (owner,
  Gate B); and three tips (neighbourhood max, KST
  hours, the right PARDIG for your period) get the most out of it. Inside Korea, KMA radar is the
  fine-grained live map; one line says so and says what PARDIG adds (global, gap-free, 15-min,
  history to 2016 and LR to 1999, one open bucket, CC BY).
- **Main question:** If you need a free global rain map that works for Korea, which one should
  you use, and how much should you trust its heavy-rain numbers?
- **Prior work:**
  - PARDIG paper, Shalev et al. 2026 (https://arxiv.org/html/2611.13941): CSI against JMA
    Radar-AMeDAS over Kyushu, PARDIG-NRT / IMERG Final / Early 0.51 / 0.37 / 0.34 at 1 mm/h,
    0.17 / 0.09 / 0.08 at 15 mm/h; 36,678 gauges worldwide; no Korea anywhere.
  - PARDIG docs (https://developers.google.com/weathernext/guides/pardig.md.txt): NRT and LR
    variants, 75 mm/h cap, about 2-8 h latency, CC BY 4.0.
  - Jung et al. 2024, KJRS 40(3) (https://koreascience.kr/article/JAKO202418543254210.page):
    IMERG V07 Final against 95 ASOS, hourly 2021-22, r <= 0.55, heavy rain underestimated.
  - Kim et al. 2023, APJAS (https://link.springer.com/content/pdf/10.1007/s13143-023-00323-7.pdf):
    ERA5 underestimates Korean JJA rain, grid too coarse for local heavy rain.
  - Cho 2023, Water 15:2898 (https://www.mdpi.com/2073-4441/15/16/2898): IMERG-driven HEC-HMS
    NSE 0.776 vs 0.895 with gauges, one Korean basin.
  - The owner's own landslide post (blog PR #112, `post/korea-landslide-hazard`): PARDIG beat
    IMERG for spotting Korean landslides, with "no comparison with Korean rain gauges" as its
    stated limit. This post answers that limit.
- **What this post adds:** the first check of PARDIG against Korean ground gauges (none found in
  papers, blogs or GitHub as of 2026-12-18), hourly and at all of ~600 stations, plus the
  practical question no validation paper asks: which map, with its real latency, sees a river
  rise coming.
- **Probe results:**
  - P1 (`results/probe/p1_pardig.json`): both PARDIG variants read anonymously; NRT 2016-01-01
    07:45 to 2025-12-31 23:45 (350,657 steps), **LR 1999-2023** (876,576 steps, a variant the
    task did not name; driven by ERA5 + GridSat-B1 + microwave per the docs). A full 10-year
    15-min series at the Seoul cell reads in 0.46 s (LR 25 years in 2.3 s), 0 NaN; peak
    68.8 mm/h. Newest live NRT frame 4.31 h old at 2026-12-17 20:48 UTC.
  - P2 (`results/probe/p2_seoul_20220808.json`): Seoul 2022-08-08, box 37.4-37.7 N,
    126.8-127.1 E: PARDIG NRT's heaviest hour is 46.9 mm/h at 37.5 N 127.0 E (11-12 UTC,
    20-21 KST), LR 44.7 mm/h; the widely reported Dongjak AWS figure for that hour is
    141.5 mm/h (press value, not yet pulled from KMA). About 3x, in the 2-3.5x range the owner
    named; the research found no published source for that range, so E2 measures it.
    Correction (review E2-2): that 3x set a press figure (likely a moving 60-min maximum) against
    the box's wettest PARDIG cell. KMA's clock hour at that AWS (기상청, hour ending 21:00 KST) is
    136.5 mm; PARDIG's own cell 24.1 mm (5.7x), its 3x3 maximum 39.7 mm (3.4x). The post quotes
    these matched numbers; H2's 1.5-4 band is about the median over all hours >= 30 mm/h.
  - P3 (`results/probe/p3_imerg_hh.json`, `p3_imerg_timing.txt`): IMERG V07 half-hourly Early
    and Final both answer OPeNDAP Korea-box requests (about 11 KB each). Typical 1.3-2.2 s per
    request, the first hit on a Final file about 24 s; gpm1 refused connections, gpm2 worked.
    Early files end in `.V07B.HDF5` (not `.RT-H5`). This sets D3 at 6-8 h.
  - P4 (`results/probe/p4_era5.txt`): ARCO ERA5 raw `tp` files answer range requests; 2025 files
    are 49.8 MB, 2026 files 21 MB, so the 2026 layout differs and the per-file header parsing
    from the landslide repo is required (or keep to <= 2025).
  - Access probes for KMA and HRFCO: see "Data access".
- **Narrative style:** Comparison spine with one explainer section (what each map is made of),
  because the material is the same task (hourly rain at the same gauges) done by four products,
  and the reader leaves with "use this one, this way". Tone is the showcase tone of the Seoul NB3
  post: upbeat, tips not critique, caveats short; verification lives in the repo.
- **Flow (Phase 3, 2026-12-18):** T3, SCQA then the pyramid: the situation (free global rain
  maps, the landslide post's swap), the complication (no one has checked PARDIG against Korean
  gauges), the question, the answer, then supporting sections that don't overlap (sees the rain,
  how hard, the river, which to use). Fits a comparison; the last three published posts used
  T7/T1 (Lyria), investigation (rotation) and T2 (int4 kernel), the landslide post T3 with S3.
- **Summary form:** S6, decision rule (if you need ... use ... because ...), early in the post:
  the reader's question is "which map", and no recent post used S6 (S7, none, S5; landslide S3).
- **Hypotheses:**
  - H1: PARDIG NRT has a higher CSI than IMERG Final, IMERG Early and ERA5 at 1 and 10 mm/h, on
    the held-out years 2024-2025 and on 2021-2023 (false if IMERG Final's CSI is equal or higher
    at either threshold on 2024-2025, bootstrap CI over days; ETS checked alongside).
  - H2: beyond what any 10 km map loses at a point, PARDIG understates heavy hourly rain less than
    IMERG and ERA5. Measured as each product's median gauge/product ratio at gauge hours
    >= 30 mm/h divided by the same ratio for a second gauge in the same cell (the floor a perfect
    cell would show). False if PARDIG's excess ratio is not the smallest of the three satellite
    and AI products, or if PARDIG's raw ratio falls outside 1.5-4 (the "2-3.5x" figure has no
    published source; this measures it).
  - H3: IMERG and ERA5 misplace the diurnal peak by >= 2 h; PARDIG within 1 h (repo).
    **Round 1 outcome: inconclusive** (phase CIs span about 12 h); at most one repo sentence.
  - H4: on basins whose stage crosses its 관심 level more than about 6 h after the basin rain
    trigger (pre-registered grid 10/20/30 mm per 3 h), PARDIG's lead after its publishing delay
    is above zero and not shorter than IMERG Early's; on small urban streams only real-time gauges
    lead. False if PARDIG's median lead after latency is <= 0 h on those basins, or if PARDIG
    minus IMERG Early lead has a CI entirely below zero.
    **Round 1 outcome: false as registered** (slow basins, PARDIG minus Early after delay -2.2 h,
    CI [-3.8, -1.2] in the frozen run); with frequency-matched triggers on 2024-2025 the two maps
    see a rise equally (before delay 0.0 h, CI [-1.5, 1.0]; after delay -1.0 h, CI [-2.4, 0.9],
    PARDIG's later publishing). On that slow class the gauges warn 5.75 h ahead after delay, but
    the class is selected on the gauges' own lead (circular, review D3-1); on the unselected
    small and medium rivers (matched, X = 10, 70 rises) the after-delay medians are gauges 3.8 h,
    IMERG Early 0.7 h, PARDIG 0.5 h. The owner's clause now reads "about 4 hours ... under an
    hour" (Gate B decisions, below). E3 frozen 2026-12-18.
  - H5: PARDIG NRT's newest frame is about as fresh as IMERG Early's (paired samples, median
    difference with range); ERA5 runs days to months behind and IMERG Final V07 half-hourly
    stops at 2025-09-30 on GES DISC today.
- **Structure:**

  | part | section | job | words |
  |---|---|---|---:|
  | opening | (no heading) | the landslide post's open question; PARDIG is free, global, 15-min; what I checked; TL;DR | 300 |
  | explainer | Four rain maps, one ruler | what each map is made of (PARDIG NRT from SatWeave + HRES, IMERG, ERA5), 600 gauges, one-line matching rule | 400 |
  | comparison 1 | Does it see the rain? | CSI by intensity, headline figure; ceiling sentence | 500 |
  | comparison 2 | How hard is it raining? | heavy-rain underestimation, Seoul 2022-08-08 map with gauges; the fix that helps | 500 |
  | applied | Watching the river rise | PARDIG and IMERG Early see a rise equally, PARDIG an hour later; real-time gauges keep about 4 h of warning, the maps under an hour (review E2-12, Gate B) | 350 |
  | guide | When to use which | latency table, three tips, code to read one station in 0.5 s | 400 |
  | close | What's next, Further reading | WeatherNext 3 trained on PARDIG as the next step; links | 200 |

- **One post or a series:** **separate post, decided by the owner 2026-12-18** (not merged with
  the landslide post). The criterion that was used to propose it (one post, with a merge fallback,
  owner, 2026-12-18), kept for the record. Decided after
  Phase 2 round 1, on the Han-basin first pass (keyless WAMIS gauges and stage, expected about a
  day after Gate A, before 2026-12-21) and confirmed with the KMA nationwide pull if the key has
  arrived:
  - **Separate post** if both hold: (a) on held-out 2024-2025, PARDIG NRT's CSI beats IMERG Final
    at 1 or 10 mm/h with a bootstrap CI clear of zero, or E2 shows a heavy-rain story beyond the
    paper (excess over the gauge-pair floor clearly smaller than IMERG's); and (b) E3 has at
    least 15 관심 crossings on non-dam-regulated stations, with at least one basin class where
    PARDIG's median lead after latency is above zero.
  - **Merge** if (a) only repeats the paper's ranking with a small margin, or (b) fails (thin
    stage data, or no basin class with a positive lead): the gauge result becomes one short
    section of the landslide post (blog PR #112, `_posts/2026-12-23-korea-landslide-hazard.md`),
    before the landslide result: "PARDIG sees Korean rain better, so it catches more landslides".
    The landslide post is not edited before the owner approves the merge at that point.
  - **Stop and ask** if PARDIG does not beat IMERG at Korean gauges: that changes this post and
    weakens the landslide post's premise, so neither proceeds without the owner.
- **Title candidates:**
  1. "How Well Does Google's AI Rain Map See Korean Rain?" (question; recommended)
  2. "600 Korean Rain Gauges Check Google DeepMind's PARDIG" (claim)
  3. "Free AI Rain Maps, Checked Hour by Hour Against Korea's Gauges" (finding)
  4. (dropped 2026-12-18: the river result no longer favours one map) "Which Free Rain Map Sees the Han River Rising?"
- **Cover idea:** no words. The relation: a fine-grained rain map seen from above meeting the
  ground truth at points. Three pictures: (a) a pixel rain field over the Korean peninsula with
  tiny gauge cylinders standing in it, some full, some empty; (b) a river staff gauge whose water
  line is drawn as a rain-rate colour scale; (c) a satellite looking down at a grid while a
  single raindrop falls into a gauge below. Palette from radar rain colours on a dark slate
  ground, different from the last two covers. Chosen (owner, Gate B): candidate D, the same
  Seoul hour on PARDIG and IMERG Final side by side (docs/figures/cover_d.png), on paper.
- **Out of scope:** KMA radar (HSR) and JAXA GSMaP as scored contenders (owner question at
  Gate A; radar gets one line); forecasts (WeatherNext 3's PARDIG-trained
  precipitation head is a one-line "next" pointer, not a run); training any correction model
  beyond a quantile mapping tip; other countries; flood inundation (Seoul 침수흔적도 and road
  closures, unless the access check finds them trivially open: see "Data access"); building a
  warning system.
- **Companion repo:** `korea-rain-maps` (approved at Gate A; local, not pushed; GitHub private
  waits for the owner).
- **Target date (owner, 2026-12-18):** 2026-12-28 09:00 KST (`_posts/2026-12-28-<slug>.md`,
  `date: 2026-12-28 09:00:00 +0900`, images under `img/posts/20261228/`). The landslide post goes
  out 2026-12-25 09:00 KST and can be linked as the earlier post. Gate B well before then (the
  owner merges); the companion repo must be public by publish time (owner's call at Gate B).
- **Published:** not yet; **Announced:** not yet
- **Going public:** 2026-12-18, owner approved (trim PR #1 merged, history rewritten earlier); blog PR #119 to merge the same day, publishing 2026-12-28 09:00 KST

## Data access

Full table in `results/probe/access.md` (probes in `results/probe/access/`).

- **KMA gauges (needs the owner):** KMA API Hub, one key, three 활용신청s: ASOS 시간자료(기간)
  `kma_sfctm3.php`, AWS 시간통계 `awsh.php`, 지점정보 `stn_inf.php`. 일반회원 20,000 calls a day;
  JJAS 2021-2025 is about 14,700 AWS calls plus under 6,000 ASOS calls, so one to two days of
  pulling. data.go.kr 15057210 covers ASOS only (96 stations) and its AWS service keeps 2 days,
  so it is not the route. data.kma.go.kr is a manual web form (fallback, cross-check). KOGL type 1,
  source "기상청"; raw files stay out of git anyway, the repo publishes aggregates.
- **River stage (no key needed):** WAMIS serves HRFCO's hourly stage and rain keyless, history at
  least to 2016 (probed: Hangang Bridge stage and a Guro gauge on 2022-08-08). Flood threshold
  levels come keyless from data.go.kr 15172966. The HRFCO API key is optional (live data, its own
  threshold fields); it is bound to a registered IP and activated by email. WAMIS shows no licence
  text and HRFCO excludes third-party data from free use, so only aggregates are published.
- **Fallback while the KMA key is pending:** WAMIS also serves 26 KMA, 158 Ministry, 70 K-water
  and 29 KHNP rain gauges in the Han basin alone (Ministry gauges report whole millimetres), so
  E0, E3 and a Han-basin first pass of E1-E2 can start before the key.
- **Seoul 침수흔적도:** open yearly ZIPs (KOGL type 1); road-closure history: none open. Proposed
  out of scope (parked) to keep the post on rain maps.
- **IMERG Final V07 half-hourly ends 2025-09-30** on GES DISC (no 2026 folder as of 2026-12-18;
  `results/probe/p5_latency.txt`), so it covers JJAS 2021-2025 exactly; IMERG Early's newest file
  started 15:30 UTC on 2026-12-17, about 4.9 h before the check.

## Gate A

- **Approved:** 2026-12-18, all recommendations (via the coordinator): KMA radar and GSMaP not
  scored, one-line mention only; motive approved by the owner: the landslide post found PARDIG
  wins, and the owner wanted to check against Korean gauges whether it really sees Korean rain
  better; Seoul flood traces out of scope; repo name `korea-rain-maps`; no HRFCO key;
  separate-vs-merge criterion as written above.
- **Compute cap:** this PC's CPU for at most 30 h wall of background jobs; USD 0 cloud.
- **Addition (owner, 2026-12-18): possible forecast section.** When the KMA key arrives, first
  check only whether KMA NWP precipitation (KIM global, LDAPS) and 단기예보 precipitation exist
  for 2022 via API Hub or 기상자료개방포털. If yes, propose (not run) a section scoring WeatherNext 2
  (`gs://weatherbench2/datasets/fgn/2022-1440x721.zarr`, CC BY) vs KMA KIM/LDAPS vs ECMWF ENS at
  1-3 days against gauges, upbeat about the Google model and never disparaging KMA. If not,
  skip and note it in notes.md. WeatherNext 3 (pending access) could extend it to 2024-2025.
  **Outcome:** proposed with costs (notes.md); the owner parked it as a future separate post
  (2026-12-18), so it is not in this post.
- **Key:** arrives as `KMA_APIHUB_KEY` in ~/.secrets (mode 600, sourced by ~/.zshrc); read only by eval of that one export line,
  never printed. Phase 2 starts now with the keyless parts (WAMIS Han basin, PARDIG, IMERG,
  ERA5), E0 first.

## Owner decisions after Phase 2 round 1 (2026-12-18, about 14:50 KST, via the coordinator)

Recorded verbatim:

1. "Separate post (not merged with the landslide post). River promise becomes: "PARDIG and IMERG
   Early see a river rise equally; PARDIG is published about an hour later; real-time gauges lead
   by 6-7 h." Update brief, plan and every state file that states the old promise, then reread
   them together for contradictions."
2. "Forecast comparison: not in this post; park it in docs/notes.md as a future separate post
   (WeatherNext 3 could extend it to 2024-2025)."
3. "Stop the WAMIS rain-gauge part now: kill the WAMIS loop after (or instead of) the remaining
   gauge months, but still finish the 2022 river-stage months E3 needs (run just those); then
   rerun and freeze E3."
4. "Then continue per the research-post skill: Phase 3 draft (blog-post skill, brief as
   guideline, cover per the brief's idea and the blog's cover rules; three candidates on one
   contact sheet; the owner prefers concrete, detailed covers over abstract flat posters), draft
   review rounds, fresh-reader cover loop, then Phase 4 up to Gate B. Don't push, publish or merge
   anything."

Done: WAMIS loop stopped at 14:51 KST (held-out gauge step at 105 of 255 stations); only the
2022-06/07/09 stage months for the 40 stage stations were then pulled.

## Owner decisions at Gate B (2026-12-18, about 15:45 KST, via the coordinator)

The owner approved all four Gate B recommendations:

1. River sentence: "real-time gauges keep about 4 hours of warning; the maps give under an hour"
   (unselected small and medium rivers, after publishing delay: gauges 3.8 h, IMERG Early 0.7 h,
   PARDIG 0.5 h). This replaces "real-time gauges lead by 6-7 h" in the promise above.
2. Cover D (the same Seoul hour on PARDIG and IMERG Final) is the post cover; A-C stay in the
   repo's docs only.
3. Prepare for going public: trim on a branch (not merged), then rewrite the repo history so the
   raw WAMIS/HRFCO responses, copied KMA spec files and home paths are gone from every commit;
   verify with a full-history scan and the pipeline test. Visibility is not changed (the owner
   flips it later).
4. The coordinator pushes the blog branch and opens the PR once it is final.


## Cover redraw after Gate B (2026-12-18, about 16:00 to 17:30 KST, via the coordinator)

The owner found cover D dull and not about rain. Candidates since then, all with no words:
round 2 (E-G, `analysis/cover_v2.py`), round 3 (H-K, `analysis/cover_v3.py`), K2a/K2b and R1
(`cover_v3.py`). All of them (and A-D) are on one small sheet, `docs/figures/covers_all.jpg`.

- **Where the full-size candidates are.** To keep the repo small before it goes public, only the
  current best photo cover (`docs/figures/cover_r1_bare.png`) and the sheet are in git. The
  full-size PNGs of A-K, K2a, K2b, R1 and the old contact sheets (covers.png, covers_v2.png,
  covers_v3.png) are archived locally in `.cache/cover_archive/` (gitignored), and every one can
  be re-rendered: `uv run python analysis/cover.py` (A-D), `analysis/cover_v2.py` (E-G),
  `analysis/cover_v3.py h i j k`, `... k2`, `... r` (these write into docs/figures; don't commit
  the extra files).
- **Owner's choice (2026-12-18): K, as a mood cover.** "Seoul in a downpour", a photographic
  aerial of the Han River at night in heavy rain; the title carries the claim; no markers. K2
  (K without its light columns, plate `south1`) read as rain and as Seoul, but three rounds of
  fresh readers called its rain "a filter laid on top" and its finish "glossy, AI or stock".
  The owner then asked for new, natural plates (r1-r3). r2 and r3 carry garbled Korean lettering
  on buildings and were set aside; r1 has three small spots of fake writing or a sign, painted
  over in code (`R1_PATCHES`). R1 adds light touches (rain veils over the far city, bloom, sparse
  near streaks); R1 bare is the plate alone.
- **Fresh readers (360 px card and title, three each).** R1: Seoul yes; rain "partly"; all three
  said the added streaks look painted on. R1 bare: Seoul yes (one: "looks like a real photo, not
  AI-made"); rain weak ("overcast evening", "storm coming"); two called the haze and grade
  "filter-like" or stock. Neither passed cleanly, so it went back to the owner.
- **Decision (owner, 2026-12-18, about 17:30 KST): R1 bare is the post cover.** It is
  `docs/figures/cover_r1_bare.png` = the blog's `img/posts/20261228/cover.png` (thumb by the
  blog's `scripts/thumbs.py`), image_alt: "Night aerial of Seoul and the Han River under a heavy
  summer storm, with rain veils over the distant city. AI-generated photo (Gemini); signs removed
  in code." Built by `uv run python analysis/cover_v3.py r` from the saved plate
  `.cache/plates/r1.png`; to rebuild it exactly, keep that plate (it is not in git).
- **Plates are gitignored.** `.cache/plates/*.png` (about 8 MB each) come from Vertex AI Gemini
  image generation (the project in `GOOGLE_CLOUD_PROJECT`, model `gemini-3.1-flash-image`, 2K,
  16:9) through `analysis/cover_plate.py`; every call, its estimated cost and its full prompt are
  in `logs/cover_plates.tsv` (also gitignored). Nine plates cost about USD 0.60. The model is not
  deterministic: a cover can only be rebuilt exactly from its saved plate. To make a new one:

      GOOGLE_CLOUD_PROJECT=<project> uv run python analysis/cover_plate.py r1 "<prompt>"

  The `r1` prompt (r2 and r3 used the same): "Natural, documentary-style photograph, not HDR,
  low contrast, muted colors, slightly soft focus, shot on a full-frame camera at night: an oblique
  aerial view from a high-rise over the wide Han River in Seoul, South Korea, during a heavy
  summer monsoon downpour. Bridges cross the river and riverside roads run along both banks, dense
  apartment blocks on both sides, low mountains fading into the clouds in the background. The rain
  is seen as grey veils and sheets of falling water and thick mist that soften and blur the city
  lights into halos, not as drawn streaks. The river surface is rough and dull, pocked with rain
  ripples, with blurred reflections. Overcast sky with low heavy clouds lit faintly orange by the
  city. Realistic, understated, like a press photo of a rainstorm. No text, no signs, no letters,
  no logos, no watermark."
  The `south1` prompt (K, K2): "Photograph, high aerial view at night from above the north bank
  of the Han River in Seoul, South Korea, looking south across the wide river toward the dense
  apartment towers and office buildings of the southern districts, with dark mountains on the far
  horizon. The river runs horizontally across the lower middle of the frame, long lit bridges
  cross it, riverside expressways glow along both banks. An intense summer monsoon downpour: heavy
  visible rain streaks, low dark storm clouds, wet glowing roads, city lights reflected and
  smeared on the wet streets and the rain-rippled river, misty rain haze in the distance.
  Realistic, cinematic, deep blue and sodium orange tones. Absolutely no text, no letters, no
  signs with writing, no logos, no watermark, no captions." The other prompts (p1, nadir1,
  across1, south2, guided1; guided1 also takes the layout from `cover_v3.py guide`) are in the log.
- **Check every new plate at full size** for text, logos or garbled signs, and reject it or paint
  them over in code.
- **OSM data:** H, I and J draw the Han River and major roads from OpenStreetMap
  (`analysis/seoul_geom.py`, cached under `.cache/osm/`) and would need "© OpenStreetMap
  contributors". K, K2 and R1 use no OSM geometry, so they need no OSM credit.
- **Disclosure:** a photo cover's image_alt says "AI-generated photo (Gemini), composited in code".
