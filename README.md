# Korea's free rain maps against 639 KMA rain gauges: PARDIG, IMERG and ERA5

Google DeepMind's AI rain map PARDIG, NASA's IMERG (Early and Final) and ECMWF's ERA5, read at
every KMA rain gauge for every summer hour (June to September) and scored against what the gauge
caught, plus a test on Han River flood-gauge rises with each map's real publishing delay. In
2024-2025, years PARDIG did not train on, PARDIG catches the most rain hours at every intensity
and loses the least rain in a downpour. On small and medium Han River streams, real-time gauges
keep about 4 hours of warning after publishing delay (3.8 h median); the maps give under an hour
(IMERG Early 0.7 h, PARDIG 0.5 h). The story is in
[the blog post](https://bzantium.github.io/posts/korea-rain-maps/). This is the analysis behind
it, not a library.

## Results at a glance

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/figures/csi_by_intensity-dark.png"><img alt="Lines of CSI against rain intensity at 639 KMA gauges in 2024-2025: PARDIG NRT is highest at every intensity (0.55 at 1 mm/h, 0.21 at 10 mm/h, 0.13 at 30 mm/h), IMERG Final next (0.38, 0.16, 0.02), then IMERG Early and ERA5; one gauge predicting another in the same cell reaches 0.66 at 1 mm/h." src="docs/figures/csi_by_intensity.png"></picture>

Critical success index (hits over hits, misses and false alarms) for "at least X mm in the hour"
at 639 KMA gauges, June-September 2024-2025, each map read in the cell that holds the gauge.

| map | CSI at 1 mm/h | CSI at 10 mm/h | CSI at 30 mm/h | gauge / map at 30 mm/h+ |
|---|---:|---:|---:|---:|
| PARDIG NRT | **0.548** | **0.210** | **0.127** | **3.1x** |
| IMERG Final | 0.384 | 0.160 | 0.018 | 4.7x |
| IMERG Early | 0.326 | 0.101 | 0.008 | 7.1x |
| ERA5 | 0.347 | 0.052 | 0.001 | 19.0x |

Gauges pass a quality-control rule (KMA's own flags, physical bounds, isolated spikes), every
PARDIG-minus-other difference has a 1,000-resample day-block bootstrap interval, and a perfect
10 km map's floor (gauge against the mean of the other gauges in its cell) is 1.3x at 30 mm/h.
Every number, with the run it came from, is in [docs/results.md](docs/results.md).

## Reproduce

A CPU machine with about 3 GB of free memory and 10 GB of disk; no accelerator. To cap memory,
set `HEAVY` to a wrapper (for example a cgroup or `systemd-run --user --scope -p MemoryMax=3G`). Raw data is not
in the repo (licences and size); the pulls cache it under `.cache/` and are resumable.

```bash
git clone https://github.com/bzantium/korea-rain-maps && cd korea-rain-maps
uv sync                                          # https://docs.astral.sh/uv/

# 1. Maps (anonymous Google Cloud reads; minutes)
uv run python pull/pardig.py --variant nrt       # 2021-2025, Korea box, hourly KST
uv run python pull/pardig.py --variant lr        # 2021-2023, for E7
uv run python pull/era5.py --years 2021,2022,2023,2024,2025
# IMERG half-hourly from NASA GES DISC: needs an Earthdata login in ~/.netrc (a few hours)
bash scripts/pull_imerg.sh

# 2. Gauges: a free KMA API Hub key (apihub.kma.go.kr) with the awsh, kma_sfctm3 and stn_inf
#    services; about 1.5 h, within one day's 20,000-call limit
export KMA_APIHUB_KEY=...                        # or keep it in ~/.secrets as scripts/pull_kma.sh does
bash scripts/pull_kma.sh

# 3. River stage (keyless WAMIS) and two manual files, for E3 only:
#    .cache/hydrobasins/hybas_as_lev12_v1c.shp  (HydroBASINS Asia level 12, hydrosheds.org)
#    .cache/thresholds/wlobshmnt.csv            (data.go.kr 15172966, HRFCO flood stage levels)
bash scripts/pull_wamis.sh

# 4. Every table and figure (about 10 minutes)
RUN_TAG=cpu-$(date +%F) bash scripts/run_all.sh  # results/raw/$RUN_TAG, results/*.tsv, docs/results.md
uv run python analysis/plots.py                  # docs/figures/
```

The publishing delays (E4b) come from the servers' timestamps at the time they were taken
(`scripts/sample_latency.sh`, `bench/e4b_delay.py`); a rerun measures today's delays, not the
October to December 2026 window in the post.

## Layout

```
pull/       one puller per source (PARDIG, IMERG, ERA5, KMA, WAMIS), cached in .cache/
analysis/   readers and QC (data.py, kma_gauges.py), metrics, tables (summary.py), figures, cover
bench/      one script per experiment (E0-E7), each writing results/raw/<RUN_TAG>/<name>.json
docs/       results.md (every number), known_issues.md, figures/
scripts/    pullers' wrappers, run_all.sh, post_snippet.py (the post's code block)
archive/    research-post/: the plan, reviews and probes behind the post (see its INDEX.md)
```

## What's here

| Post section | Script | Raw file | Table |
|---|---|---|---|
| Four rain maps and 639 gauges (QC, clocks) | `bench/e0_alignment.py`, `bench/e0b_asos_check.py` | `results/raw/cpu-2026-12-18/e0_alignment.json`, `e0b_asos_check.json` | alignment, asos_check, qc |
| PARDIG catches the most rain hours (CSI, ceiling) | `bench/e1_detection.py` | `e1_*_*.json` | detection, ceiling, diurnal, monthly_bias |
| Read the wettest of nine cells (Seoul map, 3x3) | `bench/e0c_seoul_map.py`, `bench/e2b_nbhd.py` | `e0c_seoul_map.json`, `e2b_nbhd.json` | case_seoul, nbhd |
| Every map reads a downpour low (ratios) | `bench/e2_heavy.py` | `e2_*_*.json` | heavy, qq |
| A river rise, seen from orbit | `bench/e3_river.py`, `bench/e4b_delay.py` | `e3_river.json`, `e4b_delay.json` | river, river_paired, river_setup, delay |
| Ten years at one gauge (code block, LR tip) | `scripts/post_snippet.py`, `bench/e7_lr_vs_nrt.py` | `results/probe/post_snippet.txt`, `e7_lr_vs_nrt.json` | lr_vs_nrt |
| Figures and cover | `analysis/plots.py`, `analysis/cover.py` (cover D) | `docs/figures/` | |

## Known issues

See [docs/known_issues.md](docs/known_issues.md).

## Development

```bash
uv run python -m pytest -q tests/                # CPU tests: metrics, QC rule, pipeline on toy data
bash scripts/check_secrets.sh                    # no keys or URLs with keys in tracked files
```

## Acknowledgments

Built on open data from Google DeepMind, NASA, ECMWF, the Korea Meteorological Administration and
the Han River Flood Control Office. The ERA5 byte-range reader comes from the author's
[landslide repo](https://github.com/bzantium/korea-landslide-hazard).

## References

- [The blog post](https://bzantium.github.io/posts/korea-rain-maps/)
- PARDIG: [paper](https://arxiv.org/abs/2611.13941) and [data guide](https://developers.google.com/weathernext/guides/pardig) (CC BY 4.0)
- [IMERG V07](https://gpm.nasa.gov/data/imerg) (NASA GES DISC)
- [ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5), read from [ARCO-ERA5](https://github.com/google-research/arco-era5) (Copernicus licence)
- Gauge data: 기상청 (Korea Meteorological Administration), [API Hub](https://apihub.kma.go.kr/), KOGL type 1
- River stage: Han River Flood Control Office via [WAMIS](http://www.wamis.go.kr/); flood levels from [data.go.kr 15172966](https://www.data.go.kr/data/15172966/fileData.do)
- [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins) (Lehner and Grill 2013)

## License

MIT for the code. The data belongs to its providers under their own terms; this repo publishes
only derived tables.
