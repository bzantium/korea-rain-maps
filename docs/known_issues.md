# Known issues

What still breaks, and the workaround if there is one.

- **NASA GES DISC answers HTTP 500 for long stretches** (IMERG half-hourly over OPeNDAP).
  `scripts/pull_imerg.sh` retries every 10 minutes; the cache resumes where it stopped. One host
  (gpm1) refused connections during the probes, gpm2 worked.
- **WAMIS answers about one request in two, and some station-months never answer.**
  `pull/wamis.py hourly` retries and then skips a station-month that never answers; rerun the
  script to fill gaps. Eight of the 40 chosen stage stations have no stage before 2025 (the API
  says "no data"), so E3 scores 32.
- **E3 needs two files by hand:** HydroBASINS Asia level 12 (`.cache/hydrobasins/`) and the
  HRFCO flood stage levels from data.go.kr 15172966 (`.cache/thresholds/wlobshmnt.csv`). The
  levels file holds today's levels; a few may have changed since 2021.
- **Publishing delays are a snapshot.** E4b reads the servers' timestamps, so a rerun measures the
  delays of its own weeks; the post's are October to December 2026, outside the rainy season.
  PARDIG's first live week (2026-10-23 to 10-29) arrived as a 33-186 h backlog and is reported
  separately.
- **KMA API Hub's `awsh` sometimes hangs** (about one request in five never answers). The puller
  uses a 4 s timeout and quick retries; a day of all stations takes 6-7 s.
- **IMERG Final V07 half-hourly ends 2025-09-30** on GES DISC (as of 2026-12-18), so it covers
  JJAS 2021-2025 but no later summer.
