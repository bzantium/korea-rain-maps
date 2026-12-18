# Notes

Working notes and plans. Not for readers; move to archive/ before the repo goes public if they
are noise.

## Parked threads

Interesting questions that don't serve this post's promise. One entry each:

### WeatherNext 3's PARDIG-trained precipitation head as a forecast for river rises

- **Seen so far:** the PARDIG docs say WeatherNext 3 has an `experimental_tp_1hr` head trained on
  PARDIG with about 15% lower CRPS than an IMERG-trained head. Not opened here.
- **Next experiment:** for E3's large-basin events, basin rain from WeatherNext 3 at 6-24 h lead
  against the observed-map lead times.
- **Why parked:** a forecast is a different promise (seeing rain that has not fallen); the post
  names it as the next step only.
- **Own post?** Yes: "Can an AI forecast see the Han River rise a day ahead?"

### WAMIS Han-basin gauges as a second truth set

- **Seen so far:** 2022-08 and part of 2024-2025 pulled (KMA, Ministry, K-water gauges; Ministry
  gauges report whole millimetres). The loader stays (`GAUGES=wamis` in `analysis/data.py`).
- **Next experiment:** E1/E2 on the Han basin with both truth sets, to show the ranking does not
  depend on KMA's network.
- **Why parked:** KMA ASOS + AWS covers the whole country with QC fields; a second truth set
  changes no sentence (review E2-10).
- **Own post?** No; a repo check at most.

### PARDIG's 14-bin rain-rate probabilities

- **Seen so far:** the paper says the model outputs probabilities over 14 bins internally; the
  public store holds only the deterministic rate.
- **Why parked:** not published, nothing to measure.

### PARDIG LR before 2016

- **Seen so far:** E7 scores LR only on 2021-2023 (within 0.03 of NRT at 1 mm/h, weaker at
  30 mm/h). The post's tip points to LR for 1999-2015 untested (review D3-5).
- **Next experiment:** KMA AWS for JJAS 2010-2015 (about 3,300 API calls a year; one day's
  budget each) and LR for those years; LR against ERA5 there.
- **Why parked:** a tip line, not the promise; the post says it was checked on the overlap only.
- **Own post?** No; a repo check.

### A 2022 forecast comparison, 1-3 days ahead, against KMA gauges (future separate post)

- **Seen so far:** WeatherNext 2, IFS ENS, KMA UM LDAPS and global, and 단기예보 all exist for
  2022; KIM does not. The full proposal with costs follows below.
- **Next experiment:** the cheap pass (ensemble means, 24-h totals, ASOS sites), then members.
- **Why parked:** the owner decided (2026-12-18) it is not part of this post; a forecast is a
  different promise.
- **Own post?** Yes, a future separate post; WeatherNext 3 could extend it to 2024-2025.

#### Proposal (not run): a 2022 forecast section, 1-3 days ahead, against KMA gauges

Owner's Gate A addition. Checked 2026-12-18 with the KMA key (`results/probe/kma_access.md`)
and WeatherBench 2 metadata (chunk sizes read with `fs.info`, no data pulled). Nothing here is
run until the owner says so.

- **Contenders, all for JJAS 2022:**
  - WeatherNext 2 (FGN, `gs://weatherbench2/datasets/fgn/2022-1440x721.zarr`, CC BY): 64
    members, inits every 6 h, leads 6 h to 15 days, `total_precipitation_6hr` and `_24hr` at
    0.25 deg. Ensemble mean in `..._mean.zarr`.
  - ECMWF IFS ENS (`gs://weatherbench2/datasets/ifs_ens/2018-2022-1440x721.zarr`): 50 members,
    same variables and grid; ensemble mean alongside. (IFS HRES is in WeatherBench 2 too, as a
    deterministic reference, if wanted.)
  - KMA UM LDAPS (1.5 km) and UM global (N128 here) through API Hub `um_grib_pt_tmfc.php`
    (point values per forecast time; 2022 answers).
  - KMA 단기예보 grid (`nph-dfs_shrt_grd`, 5 km, hourly leads to +72 h; 2022 answers).
  - KIM is not possible: API Hub has no 2022 KIM data (only recent samples).
- **Scoring:** 6-h and 24-h totals at the ~600 QC'd ASOS + AWS gauges (the same truth set as
  E1), leads day 1, 2, 3, inits 00 UTC (and 12 UTC for the global models); CSI at 1/10/30 mm per
  6 h and 10/50/100 mm per day, ensemble mean plus the ensembles' probability of >= threshold
  (Brier score, reliability) for WeatherNext 2 and IFS ENS; block bootstrap over days as in E1.
  Framing per the brief: upbeat about the Google model, KMA's models are the local reference
  and are never run down (UM LDAPS at 1.5 km is expected to win on heavy local rain at day 1;
  that is said plainly as a strength of a regional model).
- **Cost on this PC (USD 0 cloud):**

  | piece | how | volume | est. wall |
  |---|---|---|---:|
  | WeatherNext 2 mean | 244 inits x 12 leads (6-72 h), 3.4 MB a chunk, Korea cropped | about 10 GB read, < 50 MB kept | 1-1.5 h |
  | IFS ENS mean | same | about 9.5 GB read | 1-1.5 h |
  | WeatherNext 2 members | 122 inits (00 UTC) x 3 leads of `total_precipitation_24hr`, 215 MB a chunk | about 79 GB read, < 300 MB kept | 3-5 h |
  | IFS ENS members | same, 140 MB a chunk | about 51 GB read | 2-3.5 h |
  | UM LDAPS + global | one call per point and init: 96 ASOS points x 122 inits x 2 models (AWS points only if the call takes many points) | about 23,000 calls, 1.2 days of the 20,000/day quota | 2-3 h |
  | 단기예보 | one grid per base time and lead hour: 122 x 72 | about 8,800 calls | 1-1.5 h |
  | scoring | CPU, under 1.5 GB | | 1 h |
  | **total** | | about 150 GB read, under 1 GB on disk | **11-17 h** |

  A cheaper first pass (means only, 24-h totals, 00 UTC, leads 1-3 days, UM and 단기예보 at the
  96 ASOS sites) is about 4-5 h and 12,000 calls. The member downloads are the bulk: streamed and
  cropped per chunk, they need about 300 MB RAM per member chunk, not disk.
- **Decision (owner, 2026-12-18):** parked as a future separate post (see the entry above).
- **Fit with the cap:** the 30 h cap has room for the cheap pass after round 2, not for the full
  version with round 2 too; the full version needs a cap raise. It also changes the promise (a
  forecast is "rain that has not fallen yet"), so it is either a short "next" section or its own
  post ("Can an AI forecast see Korean rain three days out?"), the owner's call.
