# Data notes and decisions

Decisions taken while collecting the data, in pipeline order, with the reason
for each. Source URLs are in `docs/sources.md`; results are in
`docs/data_report.md`. Nothing was modelled, interpolated or imputed.

## Layout

| Stage | Script | Main output |
|---|---|---|
| 1 Flare sites | `code/01_flare_sites.py` | `data/processed/flare_sites.csv`, `flare_sites_by_country.csv` |
| 2 FIRMS download | `code/02_firms_download.py` | `data/raw/firms/<BOX>/<SOURCE>_<YEAR>.csv.gz`, `request_log.csv` |
| 3 FIRMS filter | `code/03_firms_process.py` | `data/processed/firms/detections_<sensor>_<year>.csv.gz`, `firms_observed_nights.csv`, `firms_main_pass.csv` |
| 4 JODI | `code/04_jodi.py` | `data/processed/jodi_crude_production.csv` |
| 5 EIA | `code/05_eia.py` | `eia_intl_crude_production.csv`, `eia_us_area_crude_production.csv`, `oil_prices_daily.csv`, `oil_prices_monthly.csv` |
| 6 US areas | `code/06_us_areas.py` | `data/processed/flare_sites_us_areas.csv` |
| 7 Monthly panels | `code/07_build_monthly.py` | `data/processed/flares_monthly.csv`, `flares_monthly_us_areas.csv` |
| 8 Report | `code/08_report.py` | `docs/data_report.md` |

Shared paths, the country list, the FIRMS boxes, the sensors and the download
helper are in `code/helpers.py`. All paths are relative to the project folder.
The FIRMS key is read from `FIRMS_MAP_KEY` in `.env` (git-ignored, as is
`data/raw/` apart from three small FIRMS metadata files) and is never printed or
written to a file; logged URLs use `[MAP_KEY]`. Script numbers follow the order
they must run in. JODI (step 3 of the original data-collection plan) is `04_jodi.py`
because the FIRMS filter depends only on stages 1-2.

Stages 7 and 8 read only `data/processed/` (plus the three FIRMS metadata files),
so the panels can be rebuilt without the 1.6 GB of raw FIRMS data: run 01, 04,
05 and 06 to re-download EOG, JODI, EIA and the Census boundaries, then 07 and 08.

## Step 1 - Flare sites (EOG)

- **EOG files have coordinates**, so the ORNL fallback was not needed (its guide
  link returns a PDF; nothing was downloaded from ORNL).
- **Sheets used.** Only sheets with one row per flare (`flare*` sheets). Country
  summary sheets are skipped, as are the 2019 `all flares` sheet (it duplicates
  the 2019 upstream + downstream sheets) and the 2019 definitions sheet.
- **Years active, 2012-2016.** That file is one catalogue with yearly columns. A
  site counts as present in year *y* if `Detection_frequency_y > 0` or
  `BCM_y > 0`. Each later file is one year.
- **Linking years into one site list.** Positions jitter slightly between yearly
  catalogues. Points from different years within **0.5 km** are treated as the
  same site. The threshold comes from the data: within any single year, only
  0.3-1.6% of sites have a neighbour closer than 0.5 km, while year-to-year
  nearest-neighbour distances have a large peak below 0.2 km. Matching is done
  year by year, one-to-one (an existing site absorbs at most one point from a
  new year), so two distinct flares seen in the same year are never merged. A
  site keeps the coordinates of its first appearance. Result: 145,680 site-year
  points to 41,333 sites worldwide.
- **Check.** For 2018-2024, the number of upstream sites active per year per
  country matches EOG's own country flare counts to within a few sites. The
  remaining differences come from Neutral Zone half-counting and sites whose
  country label changes. The 2017 summary counts the whole 2012-2017 catalogue,
  so it is not comparable.
- **Country = ISO code**, taking the most frequent label across a site's years
  (ties go to the latest year). Special cases:
  - `KWTCROP` and `SAUCROP` (used only in 2024, named Kuwait and Saudi Arabia) are mapped to KWT and SAU.
  - `SAUKWTNZ` (Saudi-Kuwaiti Neutral Zone, 30 sites) is kept as its own area. Its detections are **excluded from both Kuwait and Saudi Arabia** because the JODI country notes do not say how Neutral Zone output is split.
  - 6 rows in 2012-2016 are named "Democratic Republic of the Congo" but coded AGO. They are offshore at 6.1-6.35°S, 10.7-11.3°E and are kept as Angola, following the code.
  - 1 row in 2012-2016 is named Iraq but coded IRN, on the border near the Fakka field. It is kept as Iran, following the code.
  - 18 rows in 2018-2019 have no country or ISO. If the site appears in another year with a label, it takes that label. Two sites never get one and are excluded from country totals. No country was guessed from coordinates.
  - EOG spells Russia two ways ("Russia", "Russian Federation"); both are RUS.
- **Site types.** EOG labels are normalised to a segment (upstream /
  downstream_oil / downstream_gas / midstream) and a type. EOG's definitions
  (2019 file) are: `upstream` = oil field, `gas` = gas field, `opp` = oil
  processing plant, `gpp` = gas processing plant, `lng` = LNG terminal,
  `refinery`. The 2012-2016 and 2024 files do not split upstream into oil and
  gas fields (`upstream_unsplit`), and 2012-2016 does not split LNG from gas
  plants. When a site has a specific label in another year, that label is used.
- **Sites used for the oil totals (`oil_upstream = True`).** Upstream sites not
  classed as gas fields, i.e. oil fields plus unsplit upstream sites.
  Refineries, gas plants, LNG terminals and gas fields are kept in the site
  list and in the detection file but left out of the monthly totals, because
  they do not track crude output. Among the 15 countries, only Russia (1,129)
  and Mexico (7) have sites EOG classes as gas fields.
- The list is **global** (all countries) so that each FIRMS detection can be
  matched to its truly nearest flare, even across borders. Only the 15 study
  countries (plus the Neutral Zone) are kept after matching.

## Step 2 - FIRMS download

- **API documentation checked on 2 Nov 2026 (API version 4.2.5).** Three
  findings changed the original data-collection plan:
  1. The `country` endpoint is marked "Feature currently not available", and a
     test call returned HTTP 400 "Invalid API call.". Detections were therefore
     requested with the documented `area` endpoint over bounding boxes. It is
     the same product (`VIIRS_SNPP_SP` / `VIIRS_SNPP_NRT`), queried by box
     instead of by country code.
  2. `DAY_RANGE` is now **1-5 days** per request, not 10. 5-day requests were used.
  3. Each 5-day request used about **10 transactions** (about 2 per day),
     whatever the box size, measured with the key-status endpoint. So the time
     needed depends on the number of boxes, not their area.
- **The API reaches back to 2012.** `VIIRS_SNPP_SP` runs from 2012-01-20 (start
  of the Suomi-NPP record) to 2026-07-31. `VIIRS_SNPP_NRT` runs from 2026-08-01
  to the download day. There is no earlier Suomi-NPP data, so January 2012 has
  19 days without data.
- **Six boxes** (`FIRMS_BOXES` in `helpers.py`) cover every study-country flare
  site with at least 4.4 km to spare, so every 2 km circle is fully inside a
  box. Two refinery sites are outside every box and left out on purpose:
  Kaduna (Nigeria, 10.4°N) and Hawaii (US). Both are downstream and not used
  in the oil totals, and each would have needed its own box (about 25 more
  minutes). Peak-season test requests returned at most about 100k rows (8 MB),
  so large boxes were safe.
  - `IRQ` - Iraq only, the proof run. It lies inside `MENA`, so Iraq was downloaded twice. That gives a consistency check (see the report); duplicates are removed in stage 3.
  - `MENA` (Algeria to Oman), `RUS_KAZ`, `AMERICAS` (Lower 48, Gulf of Mexico, PR/USVI, Mexico, Venezuela), `ALASKA`, `GULF_GUINEA` (Nigeria, Angola).
- **Sources and order.** SP for its whole range, then NRT only for days after
  SP ends. A `source` column records which product each detection came from.
  **NOAA-20 and NOAA-21 were not used**, to avoid double counting flares.
- **No SP/NRT overlap.** On the download day the API served Suomi-NPP NRT only
  from 2026-08-01, the day after SP ends. No day has both sources, so the two
  cannot be compared directly through the API.
- **Suomi-NPP gaps.** FIRMS lists 80 days with missing Suomi-NPP SP data,
  including **2026-04-28 to 2026-06-02 (36 days)**, 2026-03-10 to 03-12 and
  2026-07-11 to 07-16. That is exactly during the 2026 Gulf shut-ins. NRT is not
  available for those dates through the API, and the gaps were **not filled**
  with another satellite. A request over a missing period returns HTTP 200 with
  an empty body. The log keeps that distinct from "header only" (data, no
  fires).
- **Correction from the quick test (2 Nov 2026).** The FIRMS list and the API
  disagree about May 2026. The API returns a full month of Suomi-NPP SP data
  for 2026-05-01 to 05-31 (satellite `N`, version 2), even though the list says
  missing. These rows look genuine:
  - none of them duplicates a NOAA-20 row;
  - they pass about 18 min before NOAA-20 each night, like every other month;
  - the ratio of night rows to NOAA-20's is normal (1.02).

  Over the Kuwait/Saudi box, the UTC days with no Suomi-NPP rows are:
  2025-07-05 to 07-07 and 2025-11-11 (both unlisted), 2026-03-09 evening to
  03-12, 2026-04-28 to 04-30, 2026-06-01 to 06-02, and 2026-07-10 evening to
  07-16. **Decided 29 Nov 2026:** trust the data the API returns
  rather than the list. A night counts as observed when its main pass has rows
  (the quick test's `api_data` rule). The gap list is not used.
- **Rate limit.** Requests start at least 1.5 s apart (about 4,000
  transactions per 10 minutes, under the 5,000 limit). The key's usage is
  checked every 50 calls and the script waits if it passes 4,000. Errors are
  retried with back-off.
- **Resuming.** Raw data are stored as one gzip CSV per box / source / year,
  exactly as returned by FIRMS. A year file is written (atomically) only once
  all its requests have succeeded, so a re-run skips finished years. Stage 3
  refuses to run until every expected file exists.
- **Download day is partial.** NRT for 2 November 2026 was still arriving
  during the download, so November 2026 covers 1-2 November only and the 2nd
  is incomplete.

## Stage 3 - Night detections at flare sites, and observed nights

Run on 29 November 2026 over all 146 raw files (Suomi-NPP: 6 boxes x 16 files;
NOAA-20: 5 boxes x 10 files) in about 12 minutes. The two sensors are processed
as separate series and never added together.

- Only `daynight == "N"` rows are kept. All FIRMS confidence levels
  (`l`/`n`/`h`) and detection types are kept, with their columns, so they can be
  filtered later. NRT files have no `type` column, so `firms_type` is empty for
  NRT rows. The `satellite` column says `N` for Suomi-NPP and `N20` for NOAA-20
  (SP and NRT alike); `source` names the product.
- Each night detection is matched to the **nearest site in the global EOG
  list** using exact great-circle (chord) distance. It is kept if that site is
  within **2 km** and belongs to a study country or the Neutral Zone.
- Duplicates from overlapping boxes are removed on (source, latitude,
  longitude, acq_date, acq_time, satellite). For Suomi-NPP this removes exactly
  the rows seen through the IRQ box (Iraq's detections through IRQ and through
  MENA are identical: 1,331,389 SP and 22,253 NRT detections in both, with the
  same FRP). One exact duplicate row in the NOAA-20 2024 data was also dropped.
- **Night date and month.** FIRMS times are UTC. One night's overpasses can
  straddle UTC midnight (Iraq's are around 22:30 UTC), so each detection gets a
  local-solar `night_date`: the night runs from local solar noon to the next
  noon and is labelled by the morning date. `month` is taken from `night_date`.
  As a result, a few detections near month ends fall in the neighbouring month
  compared with their UTC date.
- **Files.** Detections are written per sensor and UTC year of acquisition,
  `data/processed/firms/detections_<sensor>_<year>.csv.gz` (24 files, 10-14 MB
  each; 8.35 million Suomi-NPP and 4.92 million NOAA-20 detections in all). They
  keep the FIRMS columns, the `night_date`, the nearest flare's `site_id` and
  the distance to it. EOG site attributes (country, segment, type, oil-upstream
  flag) are not stored, because EOG states no licence: stage 7 restores them by
  joining `flare_sites.csv` on `site_id`, and stops if any detection is more
  than 2 km from its site (which would mean `01_flare_sites.py` was rerun on
  changed EOG files and the site ids no longer match).

### Observed nights (`firms_observed_nights.csv`)

A night with no detection at a country's flares is either a real 0 (the flares
were out) or a night the satellite did not see. **Rule (decided 29 Nov 2026):**
use the data, not FIRMS' missing-day list; a night is observed when
its main pass has at least one night row. The full boxes span up to 157 degrees
of longitude, so the rule is applied per country:

- **Observation area.** Each country's area is every 1-degree cell holding one
  of its oil-upstream flare sites, plus the 8 neighbouring cells (roughly
  100-300 km around the sites). All night rows count, of any fire type and
  confidence, whichever flare (if any) they are near. The area is deliberately
  wider than the country's own flares: if only the country's own detections
  counted, a night on which its flares really went dark (Kuwait, April 2026)
  would become "not observed" instead of 0, hiding exactly the events the
  project is about. The neighbouring cells add other heat sources (other
  countries' flares, industry, fires) that are still seen on such a night. The
  IRQ box is left out of these counts because MENA contains the same rows.
- **Main pass.** The UTC day that holds most of a night's rows. VIIRS crosses at
  about 01:30 local solar time, so east of about 22.5 E the pass falls on the
  UTC day before the night's date, and west of it on the same day. It is found
  from the data per country and sensor (`firms_main_pass.csv`): at least 96% of
  the rows fall on one day for 13 countries. For **Angola and Libya** (about
  83/17 for both sensors) the crossing falls on either side of UTC midnight from
  night to night, so either day counts as the main pass. For these two countries
  a night whose main pass is lost but which has a few rows on the other UTC day
  would still count as observed; this can only happen next to a data gap.
- **Observed** = the main pass left at least one row in the area. Detections on
  other nights are dropped by stage 7 (40 detections in all), so the numerator
  and the denominator of "FRP per observed night" cover the same nights.
- **Result.** 98-99% of nights are observed for most countries and both sensors;
  Kazakhstan 97%, Nigeria 92-94% and Angola 88-89%, because of cloud over the
  whole area (Nigeria's rainy season, Angola's offshore sites). No month has
  zero observed nights inside a sensor's record. The only months with fewer
  than 10 observed nights are November 2026 (the records end on 2 and 8
  November) and, for Angola, January 2012 (the record starts on the 20th).
- **Acceptance check** against the quick test (Kuwait and Saudi Arabia, the
  quick test's `api_data` rule, 2025-01-01 to 2026-07-31): Saudi Arabia agrees
  on all 577 nights for both sensors. Kuwait agrees on 570 of 577 nights for
  Suomi-NPP and 574 for NOAA-20. On every differing night the quick test called
  the night observed, but Kuwait's area had no row at all, and the quick-test
  box (about 20 x 15 degrees) had only 27-217 night rows, against a median of
  637: cloud covered the area around Kuwait while parts of the large box were
  clear. These nights carry no information about Kuwait's flares, so treating
  them as not observed is the intended behaviour. Details: `docs/data_report.md`
  section 3.
- **FIRMS' missing-day list against the data.** All 49 Suomi-NPP days with no
  rows at all in the four large boxes are on the list, and all 31 days of May
  2026 on the list returned full data. The gaps the quick test found on
  2025-07-05..07 and 2025-11-11 are partial: those days have rows elsewhere in
  the world but not over the Gulf. Only a check per area catches them, which is
  why observation is decided per country. NOAA-20: the 6 listed days are the
  only empty days.
- **High-latitude summer.** Around midsummer the sun barely sets over West
  Siberia, the Russian Arctic, Alaska's North Slope and northern Kazakhstan, so
  VIIRS labels fewer overpasses there as night. At the country level the effect
  is modest because each country's area still has night rows elsewhere (for
  Russia, FRP per observed night in May-June is about 80% of its average month;
  see the seasonal profile in the data report). In the US-area panel, Alaska's
  midsummer months show near-zero heat rather than gaps, because US areas use
  the United States' observed nights.

## Step 3 of the data-collection plan - JODI

- Files: annual primary CSVs 2012-2025 plus `primaryyear2026.csv`. Rows kept:
  `ENERGY_PRODUCT = CRUDEOIL`, `FLOW_BREAKDOWN = INDPROD` (production), the 15
  `REF_AREA` codes. All units are kept in `jodi_crude_production.csv`: KBD
  (thousand barrels/day), KBBL (thousand barrels), KTONS (thousand tonnes),
  KL (thousand kilolitres), CONVBBL (barrels per tonne conversion factor).
- **Panel unit: KBD.** Wherever any unit has a number, KBD does too. When KBD is
  `-`, no other unit has a value.
- **Symbols** (JODI assessments page): `-` data not reported, `..` conversion
  factor not available, `x` unit not applicable, `N/A` not applicable. Symbols
  are kept in `obs_symbol` and the value is left empty.
- **Quality flags** (`ASSESSMENT_CODE`): 1 blue = reasonable comparability,
  2 yellow = consult metadata / use with caution, 3 white = not assessed,
  4 purple = under verification. Codes can differ between units in the same
  country-month (1,447 cases), so each unit keeps its own code. The panel uses
  the KBD code.
- **Country notes worth knowing** (from `jodi-oil-country-note.xlsx`):
  - **UAE data cover only Abu Dhabi**, with condensates included from January 2013. Flare sites in other emirates have no matching production figure.
  - Nigeria's crude includes condensates. Venezuela's includes heavy and extra-heavy oil.
  - US data exclude US territories, and there is a series break between December 2013 and January 2014.
  - Kazakhstan and Oman report in tonnes, and Russia in million tons, so their KBD values are JODI conversions.
  - No note mentions the Saudi-Kuwaiti Neutral Zone.

## Step 4 - Monthly panels (`flares_monthly.csv`, `flares_monthly_us_areas.csv`)

Rebuilt on 29 November 2026 by `07_build_monthly.py` from `data/processed/` only.
Heat columns come in two sets with the same names, `snpp_*` (Suomi-NPP: SP, then
NRT from 2026-08-01; the main series) and `n20_*` (NOAA-20, from 2018-04-01: the
check series). They are never added or averaged.

| Column | Meaning |
|---|---|
| `country`, `month` | country name; `YYYY-MM` (from the local-solar night date) |
| `<sensor>_nights_observed` | observed nights in the month (stage 3 rule) |
| `<sensor>_frp_sum_mw` | sum of FIRMS fire radiative power (MW) of night detections at oil-upstream sites, observed nights only |
| `<sensor>_detections` | number of those detections |
| `<sensor>_active_sites` | distinct oil-upstream sites with at least one detection |
| `<sensor>_nights_with_detection` | observed nights with at least one detection |
| `<sensor>_frp_per_night_mw` | `frp_sum_mw / nights_observed`: heat on an average observed night |
| `<sensor>_nrt_share` | share of the month's detections from the near-real-time product (empty if no detections) |
| `jodi_crude_kbd` | JODI crude oil production, thousand barrels per day |
| `jodi_assessment_code` | JODI quality flag for that KBD value |
| `eia_crude_kbd` | EIA crude oil including lease condensate, thousand barrels per day (estimates) |

- One row per country and month, January 2012 to November 2026 (2,685 rows).
- **Empty versus zero.** A sensor-month with no observed night has all its heat
  columns empty except `nights_observed`, which is 0 (it counts observed
  nights). In an observed month, no detection at the country's sites is a real
  0. JODI is empty where not reported. Nothing is interpolated.
- Partial months (the first and last month of each record) keep their values;
  `nights_observed` says how much was seen, so the analysis can drop them. The
  notebooks use a month only when it has at least 10 observed nights.
- The US-area panel has the same heat columns per EIA area (`area`) plus
  `eia_crude_kbd`. It uses the United States' observed nights (the main pass is
  on the same UTC day everywhere in the US).
- **Seasonality.** FRP per observed night has a strong calendar-month cycle that
  crude output does not share (data report, section 4): Kazakhstan's winter
  months are about half its average, Nigeria's July-September about half, the
  United States' January-March about two thirds; Iraq and Iran peak in summer.
  The panel keeps the measured values; the models remove each country's average
  calendar pattern, estimated on the training years only.

## Quick test - Kuwait and Saudi Arabia, January 2025 to November 2026

Script: `code/quicktest_kwt_sau.py`. This test was run before the full
run, which was paused with Iraq 2012-2018 saved. Iraq 2019 had reached
2019-08-19 when the earlier session ended, but it was not saved, because year
files are written only when complete.

- **Box** `34.82,17.26,55.27,31.89`: the smallest box around Kuwaiti and Saudi
  oil-upstream flare sites, plus 0.05° (at least 4.7 km). It also contains
  Bahrain, Qatar and parts of Iraq, Iran, UAE, Jordan and Yemen. Detections are
  matched to their nearest site worldwide, so flares there are not credited to
  Kuwait or Saudi Arabia. The Neutral Zone stays excluded from both countries.
- **Two separate series**, never summed: `VIIRS_SNPP_SP` and `VIIRS_NOAA20_SP`.
  Both end on 2026-07-31, so August to November 2026 have no satellite values.
  NRT was not used: the request named standard processing only.
- **Observed night.** A night is labelled by its local morning date. Over this
  box its main pass falls on the previous UTC day (21:00-24:00 UTC), with a
  short tail just after UTC midnight. A night counts as observed only if both
  UTC days were downloaded and the main pass has at least one night row in the
  box. With the default rule (`gap_list`), the main-pass day must also not be
  on FIRMS' missing list. With `--night-rule api_data`, the list is ignored.
  Detections on unobserved nights are dropped. On observed nights the box
  always had at least 27 night rows (Suomi-NPP) or 31 (NOAA-20); low-count
  nights are mostly low for both sensors (cloud).
- **Empty versus 0.** A month with no observed night has empty FRP, detections
  and active sites. `days_observed` is the one column that shows 0 there, since
  it is the count of observed nights. In an observed month, no detections at a
  country's sites is a real 0.
- **Columns** (`quicktest_kwt_sau_monthly.csv`):
  - `frp_per_observed_day_mw`: sum of night FRP at the country's oil-upstream sites ÷ `days_observed`.
  - `detections`, `active_sites`: not normalised.
  - `jodi_crude_kbd`, `jodi_assessment_code`: from JODI.
- **Changes** (`quicktest_kwt_sau_changes.csv`): % change from 2026-02 to 2026-03,
  2026-04 and 2026-07 for every column. The two night rules give identical
  changes; they differ only for Suomi-NPP in May and June 2026
  (`*_apidata.csv` files).
- The partial-night rule matters in practice. Without it, 13 March 2026
  (one row from just after UTC midnight, main pass missing) would have counted
  as a full observed night.

## Sources added on 7 November 2026 (for robustness)

These sources were added to make the work more robust under the course
requirements. Four additions were chosen; each is kept as its own column or
file, and nothing is filled from another source.

### EIA international production - a second target (`05_eia.py`)

- Series `INTL.57-1-<ISO3>-TBPD.M`: crude oil including lease condensate,
  thousand barrels per day, monthly. This is the same concept as JODI's
  `CRUDEOIL` (which includes lease condensate and excludes NGL). All 15
  countries have values for every month from 2012-01 to 2026-06, with no gaps:
  2,610 country-months, against about 2,050 for JODI.
- These are **EIA estimates**, not national official statistics, except for the
  United States. They go in `eia_crude_production_kbd` (`eia_crude_kbd` in the
  panels), next to JODI and never merged into it.
- They cover what JODI lacks, above all the 2026 Gulf countries. From February
  to April 2026, EIA shows Iraq 4,461 to 1,420 kb/d, Kuwait 2,660 to 570,
  Saudi Arabia 10,760 to 6,600, UAE 4,032 to 2,570 and Iran 4,070 to 3,680.
  JODI has no 2026 values for Iraq, Iran, UAE, Oman, Russia or Angola.
- **Agreement with JODI** (all months where both exist, computed on 7 Nov 2026):
  - Close: US (median difference 0.1%), Mexico 1.4%, Russia 2.1%, Saudi Arabia 2.1%, Kuwait 3.3%. Monthly % changes correlate at 0.89-0.99.
  - EIA higher in levels: Algeria +21.7% and Kazakhstan +19.1%, probably because condensate is counted differently. Kazakhstan's changes still correlate at 0.94.
  - Weaker agreement: Iran (0.13; JODI ends in 2018), Angola (0.39), UAE (0.45; JODI covers Abu Dhabi only) and Nigeria (0.50).
  - So levels are not interchangeable across sources. Compare within-country changes, or use country fixed effects. `08_report.py` section 7 recomputes these figures.
- Not stated in the bulk metadata: whether EIA's Kuwait and Saudi figures include
  their shares of the Neutral Zone.

### EIA US production areas - a second, sub-national panel (`05_eia.py`, `06_us_areas.py`)

- Series `PET.MCRFP<area>2.M`: field production of crude oil, thousand barrels
  per day, for 33 states, Federal Offshore--Gulf of America and Federal
  Offshore PADD 5 (Pacific). PADD and US totals are kept as checks only. For
  August 2026 the states plus federal offshore add up to 13,963 kb/d, against
  a US total of 13,965.
- EOG gives no state for US flare sites, so each site is placed with the Census 1:500k state polygons:
  - Inside a polygon: that state (16,224 sites).
  - Offshore within state waters, measured to the nearest boundary vertex: that state (15 sites). State waters are 3 nautical miles, or 9 nm for Texas and the Gulf coast of Florida (Submerged Lands Act). EIA's state totals include state waters.
  - Further out off a Gulf state: Federal Offshore--Gulf of America. Off California: Federal Offshore PADD 5 (99 sites together).
  - Off Alaska: Alaska (13 sites), because EIA reports no separate Alaska offshore area.
  - No site was left unassigned.
- `flares_monthly_us_areas.csv` keeps the 30 areas that have both an EIA
  series and at least one oil-upstream flare site. Texas (8,233 sites), North
  Dakota (3,138) and New Mexico (1,597) dominate. Twelve areas have fewer than
  50 sites and are flagged in the report.
- Some caveats:
  - Pennsylvania, Ohio and West Virginia have many flare sites but little crude. Their flares are mostly at gas wells, which EOG's unsplit "upstream" class cannot separate.
  - A few sites fall in states with no EIA crude series (Maryland, Minnesota, New Jersey, Massachusetts, Washington, Idaho, Puerto Rico). They are probably not oil flares and are dropped by the panel.

### Oil prices (`05_eia.py`)

- Brent (`PET.RBRTE`) and WTI (`PET.RWTC`) spot prices: daily data for an
  event study around the 2026 shut-ins, and EIA's own monthly averages as
  controls. WTI is included because it is the relevant benchmark for the US
  area panel.
- They are kept in `oil_prices_*.csv`, **not** in the panels. EIA's metadata
  gives their copyright as Thomson-Reuters, so they must not be published, and
  merging them in at the analysis stage keeps the panels publishable.
- WTI closed at -36.98 USD/bbl on 2020-04-20. It is a real value; keep it in
  mind before using logs.

### NOAA-20 - added as a separate series (decided 7 November 2026)

- Suomi NPP stopped delivering new data at 15:40 UTC on 2 November 2026 (NASA
  notice in `docs/sources.md`). The Suomi-NPP record is therefore 2012-01-20 to
  2026-11-02, and "to today" can only be reached with NOAA-20 or NOAA-21.
- It was decided to download `VIIRS_NOAA20_SP` (from 2018-04-01) and
  `VIIRS_NOAA20_NRT` as a **separate series**, never added to Suomi-NPP. This
  gives an overlap of about 8.5 years to test whether results hold when the
  sensor changes. The quick test showed the two sensors agree closely month by
  month. The `IRQ` box was not downloaded for NOAA-20 because `MENA` contains it.
  The earlier note "NOAA-20 and NOAA-21 were not used" applies to the main
  Suomi-NPP series only.

### Full FIRMS download (8-9 November 2026)

- **Suomi-NPP**, run on 2026-11-08, 19:07-23:22 UTC. IRQ 2012-2018 was done
  between 2 and 8 November, before the pause for the quick test. All 6 boxes
  have 16 files: SP 2012-2026 plus NRT 2026. The request log covers every day
  from 2012-01-20 to 2026-07-31 (SP) and from 2026-08-01 to 2026-11-02 (NRT) in
  every box.
- **NOAA-20**, run on 2026-11-08 23:22 to 2026-11-09 01:44 UTC. The 5 boxes
  have 10 files each: SP 2018-2026 plus NRT 2026. The request log covers every
  day from 2018-04-01 to 2026-07-31 (SP) and from 2026-08-01 to 2026-11-08
  (NRT). FIRMS listed 6 NOAA-20 SP days with missing data.
- Neither run had a failed year. One request (Suomi-NPP, ALASKA, 2013) was
  reset by the server and succeeded on retry. No request returned an empty
  body. The raw FIRMS files total about 1.6 GB.
- The key's 5,000-transactions-per-10-minutes limit, not the 1.5 s spacing, set
  the speed. Transactions grow with the volume of data returned, so the large
  boxes took 2-7 minutes per year and the script often waited for the window to
  clear. Re-downloading everything takes about 7 hours.
- Both runs started on UTC day 2026-11-08, so the NOAA-20 run overwrote the
  Suomi-NPP run's `data_availability_20261108.csv` and `missing_days_20261108.csv`
  about four hours later. The overwritten copies were not kept. The date ranges
  each run requested are in `request_log.csv`.

### Done on 29 November 2026 (was: still to do before the full data are processed)

- NOAA-20 is processed in stage 3 and kept as separate `n20_*` columns in the
  panels.
- The observed-night rule (main pass present) replaced FIRMS' gap list; it is
  applied per country area (see stage 3 above).
- The detections are split into 24 files of 10-14 MB, by sensor and year, so the
  CC0 data can be committed. The old single file
  `firms_night_flare_detections.csv.gz` (partial Iraq run, 7 November) is no
  longer produced and is git-ignored.

## Reproduction check (30 November 2026)

The repository was cloned into an empty folder and the README's quick path was
followed exactly, in a new virtual environment built from `requirements.txt`
(which installed newer versions than those used for the paper: numpy 2.5.5,
pandas 3.1.1, scikit-learn 1.9.1). Every script and notebook ran without error
(about 12 minutes plus 3 minutes of installation).

- The EOG files had not changed. The JODI 2025 and 2026 files and EIA's bulk
  files had been revised since 2 and 7 November, and the download check said so.
  JODI now ran to September 2026 and EIA to July 2026; `helpers.LAST_MONTH`
  keeps the paper's months.
- Every result estimated on the training years was identical: regression
  coefficients, country slopes, validation grids, Gaussian-process validation,
  the Kuwait/Saudi 2026 table.
- Results that use the test months moved slightly, because JODI filled two
  previously missing 2026 country-months (162 test months instead of 160) and
  EIA revised a few 2026 values (Saudi Arabia, February to March: -30.8%
  instead of -30.3%). Mean absolute test errors changed by at most 0.05 percentage points; no
  conclusion changed (heat-only gain p = 0.095 instead of 0.107).
