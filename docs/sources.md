# Data sources

Files were retrieved on **2 November 2026** unless a section gives another date (times in UTC are in
`docs/download_manifest.csv`, which also records the size and SHA-256 hash of
every downloaded file). Raw copies are in `data/raw/` (not in git).

## 1. Flare site locations - Earth Observation Group (EOG), Payne Institute, Colorado School of Mines

Landing page: <https://eogdata.mines.edu/products/vnf/global_gas_flare.html>

Annual global gas flare files (Excel), saved to `data/raw/eog_flares/`:

| Year(s) | URL |
|---|---|
| 2012-2016 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.0298_2012-2016_web.xlsx |
| 2017 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2017_web_v1.xlsx |
| 2018 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2018_web.xlsx |
| 2019 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2019_web_v20201114.xlsx |
| 2020 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2020_web_v1.xlsx |
| 2021 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2021_web.xlsx |
| 2022 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2022_v20230526_web.xlsx |
| 2023 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2023_v20230614_web_IDmatch.xlsx |
| 2024 | https://eogdata.mines.edu/global_flare_data/VIIRS_Global_flaring_d.7_slope_0.029353_2024_v20240730_web_IDmatch.xlsx |

EOG asks users to credit the Earth Observation Group, Payne Institute for Public
Policy, and to cite:

- Elvidge, C.D.; Zhizhin, M.; Baugh, K.; Hsu, F.-C.; Ghosh, T. Methods for Global Survey of Natural Gas Flaring from Visible Infrared Imaging Radiometer Suite Data. *Energies* 2016, 9, 14. https://doi.org/10.3390/en9010014
- Elvidge, C.D.; Zhizhin, M.; Hsu, F.-C.; Baugh, K.E. VIIRS Nightfire: Satellite Pyrometry at Night. *Remote Sens.* 2013, 5, 4423-4449. https://doi.org/10.3390/rs5094423
- Zhizhin, M.; Matveev, A.; Ghosh, T.; Hsu, F.-C.; Howells, M.; Elvidge, C. Measuring Gas Flaring in Russia with Multispectral VIIRS Nightfire. *Remote Sens.* 2021, 13, 3078. https://doi.org/10.3390/rs13163078

**ORNL fallback - checked, not used.** <https://daac.ornl.gov/CMS/guides/Methane_Flaring_Sites_VIIRS.html>
was opened on the same day (it returned a 4-page PDF guide titled "Global Gas
Flare Survey by Infrared Imaging, VIIRS Nightfire, 2012-2019"). Because the EOG
files contain latitude and longitude for every site, the ORNL dataset was not
downloaded.

## 2. Night-time heat detections - NASA FIRMS (LANCE / ESDIS)

API documentation read on 2 November 2026 (API version 4.2.5 shown on the page):

- <https://firms.modaps.eosdis.nasa.gov/api/> (index; marks `country` and `countries` as "Feature currently not available")
- <https://firms.modaps.eosdis.nasa.gov/api/area/> (endpoint used)
- <https://firms.modaps.eosdis.nasa.gov/api/data_availability/>
- <https://firms.modaps.eosdis.nasa.gov/api/missing_data/>
- <https://firms.modaps.eosdis.nasa.gov/api/map_key/> (limit: 5,000 transactions per 10 minutes)

Requests used (the key is read from `.env` and never written to any file):

| Purpose | Request pattern |
|---|---|
| Detections | `https://firms.modaps.eosdis.nasa.gov/api/area/csv/[MAP_KEY]/VIIRS_SNPP_SP/[west,south,east,north]/[1-5]/[YYYY-MM-DD]` |
| Detections, recent months | same with `VIIRS_SNPP_NRT` |
| Date ranges | `https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/[MAP_KEY]/ALL` |
| Missing days | `https://firms.modaps.eosdis.nasa.gov/api/missing_data/?action=fetch_data` (public) |
| Key usage | `https://firms.modaps.eosdis.nasa.gov/mapserver/mapkey_status/?MAP_KEY=[MAP_KEY]` |

**Full download, retrieved 2-9 November 2026.** Most was retrieved on
8-9 November; the Iraq proof run for 2012-2018 was retrieved from 2 November.
Products (VIIRS 375 m active fire detections):

| Series | Product | Range downloaded | Boxes |
|---|---|---|---|
| Suomi-NPP, main series | `VIIRS_SNPP_SP` (standard processing) | 2012-01-20 to 2026-07-31 | all 6 |
| | `VIIRS_SNPP_NRT` (near-real-time) | 2026-08-01 to 2026-11-02 (satellite end) | all 6 |
| NOAA-20, check series, never added to Suomi-NPP | `VIIRS_NOAA20_SP` | 2018-04-01 to 2026-07-31 | 5 (not `IRQ`, which `MENA` contains) |
| | `VIIRS_NOAA20_NRT` | 2026-08-01 to 2026-11-08 | 5 |

NOAA-21 was not downloaded. NOAA-20 uses the same request patterns as above,
with `VIIRS_NOAA20_SP` / `VIIRS_NOAA20_NRT`. Every request (UTC time, box,
source, start date, days, rows) is in `data/raw/firms/request_log.csv`. The
availability tables and missing-day lists as served are in `data/raw/firms/`
(`*_20261102.csv`, `*_20261108.csv`).

**Quick test (Kuwait + Saudi Arabia, requested 2 November 2026).** Same `area`
endpoint, one box `34.82,17.26,55.27,31.89`, UTC days 2024-12-31 to 2026-07-31,
two products kept as separate series: `VIIRS_SNPP_SP` and
`VIIRS_NOAA20_SP` (NOAA-20 standard processing, available 2018-04-01 to
2026-07-31 that day). Raw files, request log, availability table and
missing-day list are in `data/raw/firms_quicktest/`.

**End of Suomi NPP (checked 7 November 2026).** Delivery of new Suomi NPP
science data ended at 15:40 UTC on 2 November 2026:
<https://www.earthdata.nasa.gov/data/alerts-outages/reminder-new-suomi-npp-observations-cease-november-2-2026>.
NASA's LANCE team names NOAA-20 (`VJ114IMG`) and NOAA-21 (`VJ214IMG`) as the
replacement active-fire products:
<https://www.earthdata.nasa.gov/news/blog/transitioning-from-suomi-npp-noaa-20-noaa-21-what-lance-users-need-know>.

Credit: NASA Fire Information for Resource Management System (FIRMS), part of
NASA's LANCE, operated by NASA ESDIS. The FIRMS FAQ
(<https://www.earthdata.nasa.gov/data/tools/firms/faq>) asks journal articles
to state: "We acknowledge the use of ... the NASA LANCE FIRMS
(https://earthdata.nasa.gov/firms), part of the NASA Earth Science Data and
Information System (ESDIS)". Check the FAQ for the full wording and the product
DOIs before publishing.

## 3. Official oil production - JODI-Oil World Database

Download page: <https://jodidata.org/oil/database/data-downloads.aspx>

Annual "primary" CSV files (crude oil, NGL, other), saved to `data/raw/jodi/primary_<year>.csv`:

- `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/<YEAR>.csv` for 2012-2025
- `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/primaryyear2026.csv` for 2026 (year to date; data through 2026-08)

Documentation used:

- Item names, units and colour codes: <https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf>
- Colour codes and symbols (`-`, `..`, `x`, `N/A`): <https://www.jodidata.org/oil/support/user-guide/assessments.aspx>
- Product definitions (crude oil includes lease condensate, excludes NGL): <https://www.jodidata.org/oil/support/user-guide/data-available-in-the-jodi-oil-world-database.aspx>
- Country notes (metadata): <https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx> (saved to `data/raw/jodi/`)

## 4. Second production source, US state production, oil prices - U.S. Energy Information Administration (EIA)

Retrieved on **7 November 2026** from the EIA bulk download facility
(<https://www.eia.gov/opendata/bulkfiles.php>; manifest
<https://api.eia.gov/bulk/manifest.txt>). No API key is needed. Saved to `data/raw/eia/`:

| File | URL | EIA "last updated" in the manifest |
|---|---|---|
| `INTL.zip` (International Energy Data) | https://www.eia.gov/opendata/bulk/INTL.zip | 2026-10-16 |
| `PET.zip` (Petroleum, United States) | https://www.eia.gov/opendata/bulk/PET.zip | 2026-11-04 |

Series used (each file holds one JSON series per line; `code/05_eia.py` keeps the
series id, `copyright` field and `last_updated` on every output row):

| Purpose | Series id | Units | Range kept | `copyright` field |
|---|---|---|---|---|
| Crude oil including lease condensate production, 15 countries | `INTL.57-1-<ISO3>-TBPD.M` | thousand barrels per day | 2012-01 to 2026-06 | None |
| Field production of crude oil, US states, federal offshore areas, PADDs, US total | `PET.MCRFP<area>2.M` (e.g. `PET.MCRFPTX2.M` Texas, `PET.MCRFP3FM2.M` Federal Offshore--Gulf of America) | thousand barrels per day | 2012-01 to 2026-08 | None |
| Europe Brent spot price FOB, daily / monthly | `PET.RBRTE.D`, `PET.RBRTE.M` | dollars per barrel | 2011-12-01 to 2026-11-03 | **Thomson-Reuters** |
| Cushing, OK WTI spot price FOB, daily / monthly | `PET.RWTC.D`, `PET.RWTC.M` | dollars per barrel | 2011-12-01 to 2026-11-03 | **Thomson-Reuters** |

Credit, as EIA asks: "Source: U.S. Energy Information Administration (Nov 2026)."

## 5. US state boundaries - U.S. Census Bureau

Cartographic boundary file, states, 1:500,000, 2024, KML version, retrieved on
**7 November 2026**:
<https://www2.census.gov/geo/tiger/GENZ2024/kml/cb_2024_us_state_500k.zip>
(saved to `data/raw/census/`). The polygons are clipped to the shoreline; see
`docs/data_notes.md` for how offshore sites are placed.

## 6. Licences, and what the public repository may contain

The repository must be public (Requirement 4.16). Where a licence does not allow
redistribution, it holds the code that downloads the data instead (Requirement 4.15).
`.gitignore` keeps the restricted files out.

| Source | Licence as stated by the provider (checked 7 Nov 2026) | Raw files in repo? | Derived files in repo? |
|---|---|---|---|
| NASA FIRMS (VIIRS active fire) | NASA Earthdata data use guidance: unless marked otherwise, data from NASA-led missions are **CC0**; citation strongly urged (<https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-use-guidance>) | Only the three small metadata files in `data/raw/firms/` (request log, data availability, missing-day list); the detections themselves (1.6 GB) are not | Yes: `data/processed/firms/detections_<sensor>_<year>.csv.gz` (24 files, 10-14 MB each), `firms_observed_nights.csv`, `firms_main_pass.csv`, `firms_box_daily_counts.csv`, `firms_box_overlap_check.csv`, and the quick-test nights and detections |
| EIA production series | **Public domain** ("U.S. government publications are in the public domain"; acknowledgment requested): <https://www.eia.gov/about/copyrights_reuse.php> | No (size: `PET.zip` is 56 MB); `05_eia.py` re-downloads them | Yes: `eia_intl_crude_production.csv`, `eia_us_area_crude_production.csv`, `flares_monthly_us_areas.csv` |
| EIA Brent/WTI spot prices | Series metadata: **copyright Thomson-Reuters** (EIA's reuse page excludes material licensed from companies) | No | No - `oil_prices_*.csv` are git-ignored |
| JODI-Oil World Database | Terms of use: "All such rights are reserved" for material published on the site (<https://www.jodidata.org/terms-of-use.aspx>) | No | No - `jodi_crude_production.csv`, `flares_monthly.csv`, the modelling tables `model_*.csv` and the quick-test monthly/changes files are git-ignored; `04_jodi.py` re-downloads in about a minute |
| EOG annual flare files | **No licence stated**; the page asks users to credit EOG and cite three papers | No | No: `flare_sites*.csv` (merged coordinates and years) are git-ignored and regenerated by `01_flare_sites.py`, which re-downloads the EOG files (decided 29 Nov 2026). The FIRMS detection files keep only the `site_id` of the nearest flare and the distance to it; `07_build_monthly.py` restores country and site type by joining `flare_sites.csv`, and stops if a detection is more than 2 km from its site (which would mean the EOG files changed) |
| Census boundaries | US government work, public domain | No; `06_us_areas.py` re-downloads them | Area names only, in the US panel |

Showing results in the paper (figures, small tables, cited) is normal
scholarly use. These limits concern publishing the datasets themselves.

Providers revise their files: JODI and EIA update monthly. `docs/download_manifest.csv`
keeps the SHA-256 hash of every file used, and `code/helpers.py` prints a note when a
new download differs from all recorded copies, so a reproduction can tell whether a
small difference in the numbers comes from revised source data.
