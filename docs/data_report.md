# Data report - Did the oil fields go dark?

Generated 2026-11-29 by `code/08_report.py` from the files in `data/processed/`.

## 1. Coverage of the country panel (`flares_monthly.csv`)

- Months: **2012-01 to 2026-11** (179 months); rows: **2,685** (15 countries x 179 months).
- JODI crude production rows exist for 2012-01 to 2026-08; later months are empty.
- A month counts for a sensor when it has at least one observed night (section 3).

| country | months_snpp | months_n20 | months_jodi | months_snpp_and_jodi | months_eia | last_jodi |
|---|---|---|---|---|---|---|
| Algeria | 179 | 104 | 170 | 170 | 174 | 2026-08 |
| Angola | 179 | 104 | 143 | 143 | 174 | 2023-11 |
| Iran | 179 | 104 | 75 | 75 | 174 | 2018-07 |
| Iraq | 179 | 104 | 146 | 146 | 174 | 2024-03 |
| Kazakhstan | 179 | 104 | 162 | 162 | 174 | 2026-07 |
| Kuwait | 179 | 104 | 174 | 174 | 174 | 2026-08 |
| Libya | 179 | 104 | 30 | 30 | 174 | 2026-08 |
| Mexico | 179 | 104 | 175 | 175 | 174 | 2026-07 |
| Nigeria | 179 | 104 | 176 | 176 | 174 | 2026-08 |
| Oman | 179 | 104 | 50 | 50 | 174 | 2016-02 |
| Russia | 179 | 104 | 135 | 135 | 174 | 2023-03 |
| Saudi Arabia | 179 | 104 | 176 | 176 | 174 | 2026-08 |
| United Arab Emirates | 179 | 104 | 84 | 84 | 174 | 2018-12 |
| United States | 179 | 104 | 176 | 176 | 174 | 2026-08 |
| Venezuela | 179 | 104 | 176 | 176 | 174 | 2026-08 |

## 2. Months missing from JODI

A month counts as missing when JODI has no numeric KBD value (symbol `-` = 'data not reported'). Months after 2026-08 are not yet published and are not listed per country.

| country | missing_months | missing_in_2026 (of 8) | missing ranges |
|---|---|---|---|
| Algeria | 6 | 0 | 2012-09, 2015-08, 2019-04, 2019-07..2019-08, 2024-03 |
| Angola | 33 | 8 | 2023-12..2026-08 |
| Iran | 101 | 8 | 2012-06, 2017-08..2017-10, 2018-08..2026-08 |
| Iraq | 30 | 8 | 2013-02, 2024-04..2026-08 |
| Kazakhstan | 14 | 1 | 2012-01..2012-12, 2013-11, 2026-08 |
| Kuwait | 2 | 0 | 2015-02, 2016-05 |
| Libya | 146 | 5 | 2014-04..2026-05 |
| Mexico | 1 | 1 | 2026-08 |
| Nigeria | 0 | 0 | none |
| Oman | 126 | 8 | 2016-03..2026-08 |
| Russia | 41 | 8 | 2023-04..2026-08 |
| Saudi Arabia | 0 | 0 | none |
| United Arab Emirates | 92 | 8 | 2019-01..2026-08 |
| United States | 0 | 0 | none |
| Venezuela | 0 | 0 | none |

### 2026 detail (thousand barrels per day; empty = not reported)

| country | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 |
|---|---|---|---|---|---|---|---|---|
| Algeria | 971 | 973 | 971 | 979 | 982 | 990 | 995 | 1000 |
| Angola |  |  |  |  |  |  |  |  |
| Iran |  |  |  |  |  |  |  |  |
| Iraq |  |  |  |  |  |  |  |  |
| Kazakhstan | 1049 | 1528 | 1589 | 1874 | 1825 | 1859 | 1597 |  |
| Kuwait | 2580 | 2580 | 1200 | 562 | 578 | 1650 | 1971 | 1988 |
| Libya |  |  |  |  |  | 1394 | 1391 | 1397 |
| Mexico | 1667 | 1646 | 1655 | 1652 | 1658 | 1666 | 1674 |  |
| Nigeria | 1459 | 1314 | 1383 | 1489 | 1530 | 1555 | 1505 | 1500 |
| Oman |  |  |  |  |  |  |  |  |
| Russia |  |  |  |  |  |  |  |  |
| Saudi Arabia | 10100 | 10882 | 6967 | 6316 | 6561 | 7122 | 8135 | 6238 |
| United Arab Emirates |  |  |  |  |  |  |  |  |
| United States | 13246 | 13626 | 13696 | 13934 | 13714 | 13792 | 13948 | 13850 |
| Venezuela | 924 | 1021 | 1095 | 1136 | 1179 | 1187 | 1200 | 1201 |

### JODI quality flags on reported KBD values

1 = blue (reasonable comparability), 2 = yellow (consult metadata / use with caution), 3 = white (not assessed), 4 = purple (under verification).

| country | code_1 | code_2 | code_3 |
|---|---|---|---|
| Algeria | 170 | 0 | 0 |
| Angola | 62 | 0 | 81 |
| Iran | 75 | 0 | 0 |
| Iraq | 67 | 0 | 79 |
| Kazakhstan | 0 | 0 | 162 |
| Kuwait | 174 | 0 | 0 |
| Libya | 30 | 0 | 0 |
| Mexico | 158 | 0 | 17 |
| Nigeria | 96 | 0 | 80 |
| Oman | 0 | 0 | 50 |
| Russia | 15 | 108 | 12 |
| Saudi Arabia | 176 | 0 | 0 |
| United Arab Emirates | 84 | 0 | 0 |
| United States | 176 | 0 | 0 |
| Venezuela | 56 | 0 | 120 |

## 3. Observed nights

A night is **observed** for a country and sensor when the night's main pass left at least one night-time FIRMS row (any fire type, any confidence) in the country's observation area: the 1-degree cells holding its oil-upstream flare sites plus their 8 neighbours. Heat on other nights is not used; a month with no observed night is empty, never 0. FIRMS' missing-day list is not used (see the check at the end of this section).

### Main pass

Share of each country's observation-area rows by UTC day relative to the night's date. Where one day holds at least 95% of the rows it is the main pass; otherwise either day counts.

| country | sensor | area_night_rows | share_same_utc_day | share_previous_utc_day | main_pass |
|---|---|---|---|---|---|
| Algeria | NOAA-20 | 521746 | 1.0 | 0.0 | same UTC day |
| Angola | NOAA-20 | 65136 | 0.8201 | 0.1799 | either UTC day |
| Iran | NOAA-20 | 2238168 | 0.0004 | 0.9996 | previous UTC day |
| Iraq | NOAA-20 | 1451014 | 0.006 | 0.994 | previous UTC day |
| Kazakhstan | NOAA-20 | 255926 | 0.0281 | 0.9719 | previous UTC day |
| Kuwait | NOAA-20 | 886243 | 0.0 | 1.0 | previous UTC day |
| Libya | NOAA-20 | 437083 | 0.8178 | 0.1822 | either UTC day |
| Mexico | NOAA-20 | 458340 | 1.0 | 0.0 | same UTC day |
| Nigeria | NOAA-20 | 176137 | 0.9997 | 0.0003 | same UTC day |
| Oman | NOAA-20 | 179713 | 0.0 | 1.0 | previous UTC day |
| Russia | NOAA-20 | 2023808 | 0.0394 | 0.9606 | previous UTC day |
| Saudi Arabia | NOAA-20 | 554105 | 0.0057 | 0.9943 | previous UTC day |
| United Arab Emirates | NOAA-20 | 314334 | 0.0 | 1.0 | previous UTC day |
| United States | NOAA-20 | 1455887 | 1.0 | 0.0 | same UTC day |
| Venezuela | NOAA-20 | 682866 | 1.0 | 0.0 | same UTC day |
| Algeria | Suomi-NPP | 933188 | 1.0 | 0.0 | same UTC day |
| Angola | Suomi-NPP | 123687 | 0.831 | 0.169 | either UTC day |
| Iran | Suomi-NPP | 3751031 | 0.0012 | 0.9988 | previous UTC day |
| Iraq | Suomi-NPP | 2446967 | 0.0089 | 0.9911 | previous UTC day |
| Kazakhstan | Suomi-NPP | 489496 | 0.0296 | 0.9704 | previous UTC day |
| Kuwait | Suomi-NPP | 1536403 | 0.0 | 1.0 | previous UTC day |
| Libya | Suomi-NPP | 710866 | 0.8304 | 0.1696 | either UTC day |
| Mexico | Suomi-NPP | 723557 | 1.0 | 0.0 | same UTC day |
| Nigeria | Suomi-NPP | 327658 | 0.9999 | 0.0001 | same UTC day |
| Oman | Suomi-NPP | 317971 | 0.0 | 1.0 | previous UTC day |
| Russia | Suomi-NPP | 3456855 | 0.0402 | 0.9598 | previous UTC day |
| Saudi Arabia | Suomi-NPP | 1008292 | 0.0098 | 0.9902 | previous UTC day |
| United Arab Emirates | Suomi-NPP | 561656 | 0.0 | 1.0 | previous UTC day |
| United States | Suomi-NPP | 2228099 | 1.0 | 0.0 | same UTC day |
| Venezuela | Suomi-NPP | 1214583 | 1.0 | 0.0 | same UTC day |

### Coverage

| country | sensor | first_night | last_night | nights | observed | share_observed | months_under_10_nights | months_with_0_nights |
|---|---|---|---|---|---|---|---|---|
| Algeria | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3134 | 0.997 | 1 | 0 |
| Algeria | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5333 | 0.987 | 1 | 0 |
| Angola | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 2807 | 0.893 | 1 | 0 |
| Angola | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 4735 | 0.877 | 2 | 0 |
| Iran | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3133 | 0.996 | 1 | 0 |
| Iran | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5333 | 0.987 | 1 | 0 |
| Iraq | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3132 | 0.996 | 1 | 0 |
| Iraq | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5329 | 0.986 | 1 | 0 |
| Kazakhstan | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3083 | 0.98 | 1 | 0 |
| Kazakhstan | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5253 | 0.972 | 1 | 0 |
| Kuwait | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3121 | 0.992 | 1 | 0 |
| Kuwait | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5310 | 0.983 | 1 | 0 |
| Libya | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3134 | 0.997 | 1 | 0 |
| Libya | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5335 | 0.988 | 1 | 0 |
| Mexico | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3132 | 0.996 | 1 | 0 |
| Mexico | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5325 | 0.986 | 1 | 0 |
| Nigeria | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 2942 | 0.935 | 1 | 0 |
| Nigeria | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 4993 | 0.924 | 1 | 0 |
| Oman | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3133 | 0.996 | 1 | 0 |
| Oman | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5325 | 0.986 | 1 | 0 |
| Russia | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3138 | 0.998 | 1 | 0 |
| Russia | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5339 | 0.988 | 1 | 0 |
| Saudi Arabia | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3133 | 0.996 | 1 | 0 |
| Saudi Arabia | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5331 | 0.987 | 1 | 0 |
| United Arab Emirates | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3132 | 0.996 | 1 | 0 |
| United Arab Emirates | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5325 | 0.986 | 1 | 0 |
| United States | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3134 | 0.997 | 1 | 0 |
| United States | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5331 | 0.987 | 1 | 0 |
| Venezuela | NOAA-20 | 2018-04-01 | 2026-11-09 | 3145 | 3128 | 0.995 | 1 | 0 |
| Venezuela | Suomi-NPP | 2012-01-20 | 2026-11-03 | 5402 | 5320 | 0.985 | 1 | 0 |

Months are counted from the first to the last month of each sensor's record; the partial first and last months are included. Unobserved nights are mostly cloud over the whole area (winter in the Gulf, Kazakhstan and Russia) and the satellite's data gaps.

Share of nights observed by calendar month, Suomi-NPP:

| country | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 1.0 | 1.0 | 0.99 | 0.99 | 0.99 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| Angola | 0.84 | 0.8 | 0.82 | 0.87 | 0.97 | 0.96 | 0.87 | 0.89 | 0.93 | 0.89 | 0.83 | 0.83 |
| Iran | 1.0 | 1.0 | 0.99 | 1.0 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.99 | 1.0 |
| Iraq | 1.0 | 1.0 | 0.99 | 1.0 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| Kazakhstan | 0.94 | 0.97 | 0.98 | 1.0 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.96 | 0.93 |
| Kuwait | 0.99 | 0.99 | 0.97 | 0.99 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 0.99 |
| Libya | 1.0 | 1.0 | 0.99 | 1.0 | 0.99 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| Mexico | 1.0 | 1.0 | 0.98 | 0.99 | 1.0 | 0.98 | 0.94 | 0.97 | 0.99 | 1.0 | 0.98 | 1.0 |
| Nigeria | 1.0 | 0.99 | 0.95 | 0.91 | 0.91 | 0.9 | 0.78 | 0.85 | 0.89 | 0.96 | 0.97 | 1.0 |
| Oman | 1.0 | 1.0 | 0.98 | 1.0 | 0.99 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| Russia | 1.0 | 1.0 | 0.99 | 1.0 | 1.0 | 0.99 | 0.94 | 0.97 | 1.0 | 1.0 | 0.99 | 1.0 |
| Saudi Arabia | 1.0 | 1.0 | 0.99 | 1.0 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| United Arab Emirates | 1.0 | 1.0 | 0.98 | 1.0 | 0.99 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| United States | 1.0 | 1.0 | 0.99 | 0.99 | 1.0 | 0.98 | 0.94 | 0.97 | 1.0 | 1.0 | 0.98 | 1.0 |
| Venezuela | 1.0 | 1.0 | 0.98 | 0.99 | 0.99 | 0.98 | 0.95 | 0.97 | 1.0 | 0.99 | 0.98 | 1.0 |

### Check against the quick test (Kuwait and Saudi Arabia, 2025-01-01 to 2026-07-31)

The quick test (`code/quicktest_kwt_sau.py`) used one box around both countries (34.82-55.27 E, 17.26-31.89 N) and counted a night as observed when the main pass had any night row in that box. Here each country has its own, smaller area.

| country | sensor | nights | same | observed_in_quick_test_only | observed_here_only |
|---|---|---|---|---|---|
| Kuwait | Suomi-NPP | 577 | 570 | 7 | 0 |
| Saudi Arabia | Suomi-NPP | 577 | 577 | 0 | 0 |
| Kuwait | NOAA-20 | 577 | 574 | 3 | 0 |
| Saudi Arabia | NOAA-20 | 577 | 577 | 0 | 0 |

Nights that differ (for scale: the quick-test box had a median of 637 night rows on observed nights; 1% of nights had fewer than 106):

| country | sensor | night_date | quick_test_box_rows | quick_test_observed | area_rows_here | main_pass_rows_here |
|---|---|---|---|---|---|---|
| Kuwait | Suomi-NPP | 2025-01-27 | 107 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2025-03-05 | 44 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2025-03-07 | 56 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2025-03-21 | 142 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2025-12-10 | 27 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2026-01-25 | 108 | True | 0 | 0 |
| Kuwait | Suomi-NPP | 2026-02-07 | 217 | True | 0 | 0 |
| Kuwait | NOAA-20 | 2025-03-05 | 51 | True | 0 | 0 |
| Kuwait | NOAA-20 | 2025-03-21 | 201 | True | 0 | 0 |
| Kuwait | NOAA-20 | 2026-02-07 | 176 | True | 0 | 0 |

### FIRMS' missing-day list against the downloaded data

A UTC day with no rows at all (day or night) in every large box (MENA, RUS_KAZ, AMERICAS, GULF_GUINEA) had no data; each of these boxes holds persistent flares.

**Suomi-NPP.** FIRMS lists 80 days with missing standard-processing data: 2012-03-25, 2022-07-27..2022-08-10, 2024-05-30..2024-06-03, 2024-07-10..2024-07-15, 2024-07-25..2024-07-28, 2024-09-26, 2024-11-03..2024-11-05, 2026-03-10..2026-03-12, 2026-04-28..2026-06-02, 2026-07-11..2026-07-16.
- Listed days that returned rows anyway: 31 (2026-05-01..2026-05-31)
- Requested days with no rows in any large box: 49 (2012-03-25, 2022-07-27..2022-08-10, 2024-05-30..2024-06-03, 2024-07-10..2024-07-15, 2024-07-25..2024-07-28, 2024-09-26, 2024-11-03..2024-11-05, 2026-03-10..2026-03-12, 2026-04-28..2026-04-30, 2026-06-01..2026-06-02, 2026-07-11..2026-07-16), of which not on the list: 0 (none)

**NOAA-20.** FIRMS lists 6 days with missing standard-processing data: 2023-07-19..2023-07-22, 2023-09-30, 2024-02-04.
- Listed days that returned rows anyway: 0 (none)
- Requested days with no rows in any large box: 6 (2023-07-19..2023-07-22, 2023-09-30, 2024-02-04), of which not on the list: 0 (none)

## 4. Countries with too few flare sites or detections (Suomi-NPP)

Flags: fewer than 50 oil-upstream flare sites, a median below 50 night detections per month, or more than 10% of observed months having zero detections.

| country | oil_upstream_sites | median_monthly_detections | min_monthly_detections | zero_months | months | median_active_sites | median_frp_per_night_mw | zero_month_share | lowest_cal_month_vs_mean | lowest_cal_month | flag |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 681 | 4558.0 | 306 | 0 | 179 | 129.0 | 437.4 | 0.0 | 0.81 | 02 | ok |
| Angola | 94 | 337.0 | 19 | 0 | 179 | 30.0 | 47.5 | 0.0 | 0.8 | 02 | ok |
| Iran | 758 | 7002.0 | 353 | 0 | 179 | 213.0 | 943.2 | 0.0 | 0.74 | 01 | ok |
| Iraq | 550 | 7235.0 | 295 | 0 | 179 | 150.0 | 1439.9 | 0.0 | 0.74 | 12 | ok |
| Kazakhstan | 505 | 571.0 | 29 | 0 | 179 | 41.0 | 74.0 | 0.0 | 0.47 | 01 | ok |
| Kuwait | 139 | 306.0 | 12 | 0 | 179 | 33.0 | 32.9 | 0.0 | 0.65 | 03 | ok |
| Libya | 226 | 2622.0 | 152 | 0 | 179 | 74.0 | 290.4 | 0.0 | 0.84 | 12 | ok |
| Mexico | 491 | 1397.0 | 120 | 0 | 179 | 75.0 | 226.3 | 0.0 | 0.7 | 09 | ok |
| Nigeria | 345 | 1143.0 | 42 | 0 | 179 | 102.0 | 133.3 | 0.0 | 0.38 | 07 | ok |
| Oman | 508 | 1130.0 | 151 | 0 | 179 | 61.0 | 78.8 | 0.0 | 0.76 | 07 | ok |
| Russia | 4057 | 5514.0 | 323 | 0 | 179 | 418.0 | 1138.9 | 0.0 | 0.64 | 10 | ok |
| Saudi Arabia | 1336 | 1107.0 | 116 | 0 | 179 | 85.0 | 102.0 | 0.0 | 0.74 | 04 | ok |
| United Arab Emirates | 176 | 234.0 | 75 | 0 | 179 | 25.0 | 22.1 | 0.0 | 0.5 | 03 | ok |
| United States | 16034 | 1922.0 | 48 | 0 | 179 | 495.0 | 85.3 | 0.0 | 0.61 | 02 | ok |
| Venezuela | 687 | 2694.0 | 110 | 0 | 179 | 110.0 | 487.9 | 0.0 | 0.67 | 06 | ok |

`lowest_cal_month_vs_mean` compares the weakest calendar month of FRP per observed night with the average month.

### Seasonal pattern of heat

FRP per observed night by calendar month, as % of the country's average month (geometric means of 1 + MW over months with at least 10 observed nights, 2012-2025). Crude output has little seasonality, but heat does. Likely causes are what the satellite can see - cloud and rain seasons (the Nigerian low in July-September), winter conditions (Kazakhstan, the United States) and, at high latitudes, short summer nights in which few overpasses are labelled night (the Russian dip in May-June) - and possibly some real seasonal flaring. The models therefore remove each country's average calendar-month pattern from the heat signals, estimated on the training years only (`code/helpers.py`).

| country | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 87 | 80 | 86 | 96 | 102 | 114 | 133 | 132 | 110 | 98 | 95 | 83 |
| Angola | 87 | 83 | 93 | 114 | 151 | 135 | 115 | 100 | 89 | 84 | 92 | 82 |
| Iran | 76 | 77 | 79 | 85 | 110 | 140 | 121 | 127 | 130 | 118 | 88 | 79 |
| Iraq | 76 | 74 | 80 | 81 | 97 | 135 | 141 | 142 | 140 | 115 | 87 | 74 |
| Kazakhstan | 47 | 54 | 61 | 114 | 138 | 168 | 187 | 210 | 213 | 115 | 59 | 44 |
| Kuwait | 116 | 90 | 70 | 76 | 93 | 103 | 124 | 125 | 118 | 120 | 95 | 89 |
| Libya | 96 | 84 | 89 | 88 | 85 | 99 | 108 | 112 | 114 | 128 | 114 | 91 |
| Mexico | 85 | 113 | 124 | 137 | 118 | 77 | 88 | 79 | 70 | 103 | 116 | 116 |
| Nigeria | 233 | 181 | 117 | 112 | 100 | 70 | 45 | 49 | 47 | 77 | 145 | 219 |
| Oman | 107 | 101 | 106 | 105 | 110 | 93 | 73 | 81 | 101 | 108 | 114 | 112 |
| Russia | 114 | 105 | 106 | 103 | 81 | 80 | 110 | 144 | 115 | 66 | 90 | 109 |
| Saudi Arabia | 95 | 94 | 88 | 73 | 93 | 127 | 105 | 116 | 113 | 108 | 96 | 103 |
| United Arab Emirates | 108 | 100 | 91 | 96 | 106 | 80 | 90 | 88 | 94 | 117 | 120 | 120 |
| United States | 63 | 62 | 69 | 89 | 107 | 134 | 135 | 150 | 144 | 125 | 96 | 84 |
| Venezuela | 123 | 138 | 122 | 91 | 74 | 69 | 87 | 100 | 106 | 103 | 96 | 114 |

## 5. Suomi-NPP and NOAA-20 on the same months

The two sensors are separate series. Months where both observed at least one night (2018-04 onward). FRP is per observed night; changes are month-to-month differences in log FRP per night.

| country | months_both | median_n20_vs_snpp_frp | corr_log_frp | corr_change_log_frp | corr_detections | median_nights_snpp | median_nights_n20 |
|---|---|---|---|---|---|---|---|
| Algeria | 104 | 1.0 | 0.978 | 0.923 | 0.883 | 30 | 31 |
| Angola | 104 | 1.01 | 0.828 | 0.675 | 0.932 | 27 | 28 |
| Iran | 104 | 0.99 | 0.969 | 0.885 | 0.918 | 30 | 31 |
| Iraq | 104 | 0.99 | 0.973 | 0.897 | 0.902 | 30 | 31 |
| Kazakhstan | 104 | 1.04 | 0.986 | 0.938 | 0.983 | 30 | 30 |
| Kuwait | 104 | 1.0 | 0.928 | 0.865 | 0.939 | 30 | 30 |
| Libya | 104 | 1.01 | 0.993 | 0.921 | 0.95 | 30 | 31 |
| Mexico | 104 | 1.01 | 0.929 | 0.846 | 0.933 | 30 | 31 |
| Nigeria | 104 | 1.01 | 0.973 | 0.908 | 0.994 | 28 | 29 |
| Oman | 104 | 1.03 | 0.965 | 0.837 | 0.975 | 30 | 31 |
| Russia | 104 | 1.02 | 0.962 | 0.964 | 0.966 | 30 | 31 |
| Saudi Arabia | 104 | 1.0 | 0.956 | 0.886 | 0.902 | 30 | 31 |
| United Arab Emirates | 104 | 1.05 | 0.956 | 0.824 | 0.992 | 30 | 31 |
| United States | 104 | 1.07 | 0.94 | 0.824 | 0.983 | 30 | 31 |
| Venezuela | 104 | 0.98 | 0.91 | 0.804 | 0.936 | 30 | 31 |

The two satellites fly in the same orbit, about half an orbit apart, so on a given night they see the same flares at slightly different times and viewing angles. Levels can therefore differ by a fairly stable factor, which is one reason the two series are never mixed.

## 6. Standard (SP) vs near-real-time (NRT) data

Standard processing (SP) runs to 2026-07-31 for both sensors; near-real-time (NRT) data were downloaded only for later days, so no day has both and the two cannot be compared on the same days with the API. Suomi NPP stopped delivering data at 15:40 UTC on 2 November 2026 (NASA Earthdata notice); NOAA-20 runs to the download day (8 November 2026).

FRP per observed night (MW) in 2026, Suomi-NPP (SP to July, NRT from August):

| country | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 238 | 288 | 199 | 286 | 305 | 345 | 428 | 465 | 343 | 219 | 277 |
| Angola | 40 | 37 | 42 | 43 | 33 | 34 | 31 | 25 | 25 | 25 | 29 |
| Iran | 995 | 1074 | 923 | 1377 | 1351 | 1749 | 1607 | 1280 | 1511 | 1136 | 655 |
| Iraq | 1106 | 1269 | 402 | 415 | 576 | 1031 | 1269 | 1588 | 1861 | 1310 | 657 |
| Kazakhstan | 3 | 3 | 11 | 17 | 29 | 24 | 39 | 31 | 91 | 33 | 24 |
| Kuwait | 14 | 53 | 31 | 26 | 8 | 61 | 58 | 24 | 116 | 56 | 32 |
| Libya | 365 | 459 | 378 | 484 | 450 | 530 | 568 | 584 | 529 | 431 | 247 |
| Mexico | 540 | 717 | 394 | 365 | 413 | 195 | 381 | 360 | 274 | 250 | 279 |
| Nigeria | 194 | 135 | 163 | 93 | 113 | 58 | 26 | 32 | 41 | 128 | 80 |
| Oman | 103 | 102 | 85 | 85 | 95 | 100 | 87 | 91 | 107 | 113 | 212 |
| Russia | 1489 | 1174 | 1174 | 1470 | 870 | 1061 | 1502 | 2122 | 2402 | 794 | 1389 |
| Saudi Arabia | 150 | 134 | 87 | 197 | 276 | 155 | 168 | 164 | 311 | 385 | 351 |
| United Arab Emirates | 73 | 30 | 34 | 681 | 742 | 857 | 521 | 387 | 153 | 101 | 429 |
| United States | 66 | 88 | 81 | 104 | 137 | 101 | 90 | 125 | 88 | 74 | 19 |
| Venezuela | 428 | 687 | 475 | 366 | 425 | 210 | 338 | 470 | 352 | 356 | 417 |

FRP per observed night (MW) in 2026, NOAA-20 (SP to July, NRT from August):

| country | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 237 | 289 | 204 | 261 | 284 | 331 | 471 | 487 | 352 | 230 | 224 |
| Angola | 34 | 31 | 62 | 40 | 29 | 38 | 45 | 14 | 26 | 26 | 30 |
| Iran | 923 | 1062 | 1078 | 1573 | 1380 | 1694 | 1811 | 1308 | 1446 | 1080 | 810 |
| Iraq | 1179 | 1225 | 438 | 468 | 623 | 974 | 1296 | 1581 | 1762 | 1193 | 882 |
| Kazakhstan | 4 | 2 | 9 | 17 | 31 | 30 | 45 | 33 | 88 | 32 | 12 |
| Kuwait | 15 | 66 | 26 | 31 | 8 | 62 | 57 | 21 | 101 | 51 | 34 |
| Libya | 351 | 442 | 371 | 509 | 472 | 487 | 577 | 571 | 542 | 470 | 408 |
| Mexico | 594 | 591 | 453 | 413 | 424 | 217 | 379 | 374 | 340 | 285 | 409 |
| Nigeria | 216 | 140 | 148 | 90 | 126 | 61 | 20 | 39 | 45 | 113 | 120 |
| Oman | 81 | 109 | 113 | 91 | 100 | 91 | 81 | 105 | 115 | 119 | 138 |
| Russia | 1520 | 1244 | 1262 | 1507 | 961 | 1100 | 1386 | 2252 | 2430 | 849 | 751 |
| Saudi Arabia | 151 | 142 | 66 | 243 | 259 | 139 | 165 | 149 | 302 | 422 | 267 |
| United Arab Emirates | 84 | 40 | 45 | 778 | 680 | 834 | 511 | 413 | 164 | 97 | 184 |
| United States | 62 | 80 | 87 | 110 | 132 | 111 | 111 | 152 | 94 | 95 | 60 |
| Venezuela | 342 | 607 | 466 | 347 | 414 | 266 | 300 | 449 | 401 | 347 | 371 |

## 7. Pipeline cross-check (Iraq seen through two boxes)

Iraq was downloaded twice for Suomi-NPP: through its own box (proof run) and inside the MENA box. It lies wholly inside both, so before duplicates are removed the two must agree exactly:

| country | box | source | detections | frp_sum |
|---|---|---|---|---|
| Iraq | IRQ | VIIRS_SNPP_NRT | 22253 | 145217.17 |
| Iraq | IRQ | VIIRS_SNPP_SP | 1331389 | 8125545.75 |
| Iraq | MENA | VIIRS_SNPP_NRT | 22253 | 145217.17 |
| Iraq | MENA | VIIRS_SNPP_SP | 1331389 | 8125545.75 |

`firms_box_overlap_check.csv` also lists Iran, Kuwait and Saudi Arabia, which are only partly inside the IRQ box, and the United States, which is split between the ALASKA and AMERICAS boxes; their counts differ by design.

## 8. EIA as a second production source

EIA's international series (crude oil including lease condensate, thousand barrels per day) are estimates, kept in their own column and never used to fill JODI. Where both exist, levels can differ by definition (condensate, area covered), so compare changes:

| country | eia_months | eia_last | eia_only_months | both_months | median_pct_eia_vs_jodi | corr_monthly_changes |
|---|---|---|---|---|---|---|
| Algeria | 174 | 2026-06 | 6 | 168 | 21.7 | 0.66 |
| Angola | 174 | 2026-06 | 31 | 143 | 2.9 | 0.39 |
| Iran | 174 | 2026-06 | 99 | 75 | 6.3 | 0.13 |
| Iraq | 174 | 2026-06 | 28 | 146 | 3.3 | 0.73 |
| Kazakhstan | 174 | 2026-06 | 13 | 161 | 19.1 | 0.94 |
| Kuwait | 174 | 2026-06 | 2 | 172 | 3.3 | 0.98 |
| Libya | 174 | 2026-06 | 146 | 28 | 0.6 | 0.99 |
| Mexico | 174 | 2026-06 | 0 | 174 | 1.4 | 0.91 |
| Nigeria | 174 | 2026-06 | 0 | 174 | 7.0 | 0.5 |
| Oman | 174 | 2026-06 | 124 | 50 | -0.5 | 0.99 |
| Russia | 174 | 2026-06 | 39 | 135 | 2.1 | 0.89 |
| Saudi Arabia | 174 | 2026-06 | 0 | 174 | 2.1 | 0.92 |
| United Arab Emirates | 174 | 2026-06 | 90 | 84 | -1.2 | 0.45 |
| United States | 174 | 2026-06 | 0 | 174 | 0.1 | 0.99 |
| Venezuela | 174 | 2026-06 | 0 | 174 | -6.2 | 0.75 |

Monthly changes are taken between consecutive rows where both sources report, so a change can span a JODI gap.

EIA estimates for 2026 (thousand barrels per day):

| country | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 |
|---|---|---|---|---|---|---|
| Algeria | 1170 | 1190 | 1180 | 1200 | 1180 | 1190 |
| Angola | 954 | 984 | 1074 | 1034 | 1004 | 1054 |
| Iran | 4080 | 4070 | 3850 | 3680 | 3100 | 3150 |
| Iraq | 4391 | 4461 | 1620 | 1420 | 1320 | 1945 |
| Kazakhstan | 1280 | 1809 | 1865 | 2159 | 2106 | 2147 |
| Kuwait | 2660 | 2660 | 1200 | 570 | 605 | 1390 |
| Libya | 1398 | 1368 | 1348 | 1378 | 1368 | 1368 |
| Mexico | 1745 | 1736 | 1745 | 1745 | 1748 | 1756 |
| Nigeria | 1548 | 1527 | 1525 | 1624 | 1653 | 1691 |
| Oman | 1024 | 1025 | 1053 | 1071 | 1088 | 1082 |
| Russia | 10026 | 9976 | 9977 | 9827 | 9717 | 9582 |
| Saudi Arabia | 10110 | 10760 | 7500 | 6600 | 6630 | 7290 |
| United Arab Emirates | 3972 | 4032 | 2150 | 2570 | 2680 | 4170 |
| United States | 13305 | 13711 | 13726 | 13981 | 13755 | 13792 |
| Venezuela | 830 | 980 | 1060 | 1100 | 1160 | 1160 |

## 9. US production areas (`flares_monthly_us_areas.csv`)

5,370 rows: 30 areas x 179 months. Areas are EIA production areas (states, Federal Offshore--Gulf of America, Federal Offshore PADD 5) that contain at least one oil-upstream flare site; sites were assigned by `code/06_us_areas.py`. Areas use the United States' observed nights, so Alaska's midsummer months (no night flag at the North Slope) show near-zero heat rather than gaps. Detections and FRP below are Suomi-NPP.

| area | oil_upstream_sites | months_with_eia | median_eia_kbd | median_monthly_detections | median_frp_per_night_mw | flag |
|---|---|---|---|---|---|---|
| Texas | 8233 | 176 | 4664.0 | 904.0 | 41.9 | ok |
| North Dakota | 3138 | 176 | 1138.0 | 344.0 | 12.8 | ok |
| New Mexico | 1597 | 176 | 866.0 | 128.0 | 4.6 | ok |
| Oklahoma | 580 | 176 | 420.0 | 18.0 | 0.6 | ok |
| Wyoming | 454 | 176 | 236.0 | 11.0 | 0.8 | ok |
| Colorado | 375 | 176 | 431.0 | 8.0 | 0.3 | ok |
| Pennsylvania | 320 | 176 | 16.0 | 45.0 | 1.6 | ok |
| Montana | 317 | 176 | 64.0 | 5.0 | 0.1 | ok |
| Louisiana | 184 | 176 | 127.0 | 73.0 | 3.7 | ok |
| Ohio | 147 | 176 | 64.0 | 48.0 | 2.4 | ok |
| West Virginia | 138 | 176 | 36.0 | 11.0 | 0.4 | ok |
| Utah | 102 | 176 | 103.0 | 6.0 | 0.2 | ok |
| Federal Offshore--Gulf of America | 89 | 176 | 1709.0 | 27.0 | 3.3 | ok |
| Alaska | 58 | 176 | 454.0 | 3.0 | 0.3 | ok |
| Mississippi | 57 | 176 | 46.0 | 1.0 | 0.0 | ok |
| Alabama | 56 | 176 | 14.0 | 1.0 | 0.0 | ok |
| California | 47 | 176 | 426.0 | 37.0 | 0.7 | few sites |
| Illinois | 34 | 176 | 22.0 | 0.0 | 0.0 | few sites |
| Michigan | 27 | 176 | 15.0 | 0.0 | 0.0 | few sites |
| Arkansas | 14 | 176 | 13.0 | 7.0 | 0.2 | few sites |
| Kansas | 14 | 176 | 91.0 | 4.0 | 0.2 | few sites |
| Indiana | 11 | 176 | 5.0 | 2.0 | 0.0 | few sites |
| Federal Offshore PADD 5 | 9 | 176 | 14.0 | 0.0 | 0.0 | few sites |
| South Dakota | 6 | 176 | 3.0 | 0.0 | 0.0 | few sites |
| Kentucky | 5 | 176 | 6.0 | 0.0 | 0.0 | few sites |
| Florida | 3 | 176 | 5.0 | 0.0 | 0.0 | few sites |
| Tennessee | 2 | 176 | 1.0 | 0.0 | 0.0 | few sites |
| New York | 2 | 176 | 1.0 | 0.0 | 0.0 | few sites |
| Arizona | 1 | 176 | 0.0 | 0.0 | 0.0 | few sites |
| Nevada | 1 | 176 | 1.0 | 1.0 | 0.0 | few sites |
