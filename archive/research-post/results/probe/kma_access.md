# KMA API Hub access check (2026-12-18, 12:3x KST)

Key in ~/.secrets as KMA_APIHUB_KEY (never printed). One call each:

| API (API Hub item) | Result |
|---|---|
| ASOS 1.2 `kma_sfctm3.php` | OK; Seoul 108, 2022-08-08 18 KST RN 27.7 mm |
| AWS 3.1.3 `awsh.php?var=RN` | OK; hourly RN with QC fields for all stations |
| stn_inf 1.1.1 SFC / 1.1.2 AWS | OK; 96 ASOS and 724 AWS stations (tm=2022-08-08) |
| UM 10.4 `um_grib_pt_tmfc.php` | OK for 2022: UMKR (LDAPS 1.5 km, nwp=N512) and UMGL (N128), tmfc 2022080800 |
| KIM 3.4 `kim_grib_pt_tmfc.php` | Approved (2026-03 sample works) but empty for 2022 (KIMR, KIML) |
| 단기예보 2.1 `nph-dfs_shrt_grd` | OK for 2022 and 2024; 9,295 valid of 37,697 grid values (land) |
| 2.4.2 `nph-dfs_xy_lonlat` | OK |
| 9.1 `nph-nwp_header` | parameter not found yet (nwp code); not needed |

So a 2022 forecast section could score UM LDAPS, UM global and 단기예보; KIM has no 2022 data here.
The forecast section stays a proposal for the owner (brief, Gate A addition).
