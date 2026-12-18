# Data access check, 2026-12-18

Anonymous probes only; raw responses in `results/probe/access/`. No key was used or stored.

| source | key | probe | history | limits | licence |
|---|---|---|---|---|---|
| KMA API Hub `kma_sfctm3.php` (ASOS hourly, period, max 31 days a call, `stn=0` = all) | yes, plus per-API 활용신청 | 401 "유효한 인증키가 아닙니다" without key (`kma_sfctm3.txt`) | ASOS from 1904 | 일반회원 20,000 calls and 5 GB a day | KOGL type 1, source "기상청" |
| KMA API Hub `awsh.php?var=RN` (AWS hourly stats, one hour a call, all stations; `RN_HR1`) | same key, own 활용신청 | 401 (`kma_awsh.txt`) | AWS from 1997 (awsh depth to be checked) | same | same |
| KMA API Hub `stn_inf.php?inf=SFC|AWS&tm=` (station coordinates as of a time) | same key, own 활용신청 | 401 (`kma_stninf.txt`) | | | |
| data.go.kr 15057210 `AsosHourlyInfoService` | data.go.kr key, auto-approved | 401 SERVICE_KEY_IS_NULL (`datagokr.txt`) | to D-1 | 10,000 a day (dev) | KOGL type 1 |
| data.go.kr AWS (15057084) | | | last 2 days only | | useless for history |
| data.kma.go.kr 기상자료개방포털 | login | web form: AWS hourly 1 year a query, 파일셋 for longer | | manual | KOGL 출처표시 |
| HRFCO `api.hrfco.go.kr/{KEY}/waterlevel/list/1H/{obs}/{start}/{end}.json` | yes, bound to registered URL/IP, email activation | "Hello OpenAPI" at root; fake key gives code 940 (`hrfco_*.txt`) | not stated; 1 year a 1H call | block at > 1,000 calls/min | free with source credit; third-party (K-water, KHNP, KMA) data excluded |
| HRFCO thresholds | no: data.go.kr CSV 15172966 홍수정보 제공지점별 기준수위 | not downloaded yet | | | 이용허락범위 제한 없음 |
| WAMIS `wl_hrdata` / `rf_hrdata` (HRFCO network stage and rain, plus 26 KMA, 158 Ministry, 70 K-water, 29 KHNP rain gauges in the Han basin) | **no** | works: Hangang Bridge stage 2022-08-08/09, Guro Ministry gauge 127 mm in the hour ending 21 KST (raw responses removed before publishing, review R5) | 2016 checked; Hangang Bridge record from 1918 | one month a call, pause between calls, resets on bursts | no licence text found; publish aggregates only |
| Seoul 침수흔적도 (data.seoul.go.kr OA-15636) | no | yearly ZIPs 2010-2025 | | | KOGL type 1 |
| Seoul road closures history | | none found (TOPIS is real time only) | | | |

Call budget with a KMA key (일반회원): ASOS 2021-2025 in 31-day windows about 60 calls if
`stn=0` with a range works, else about 5,800; AWS JJAS 2021-2025 one hour a call = 14,640 calls,
under one day's 20,000.
