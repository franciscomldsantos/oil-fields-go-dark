# Co-written by me and Claude Code (Anthropic), to write the data report; see the paper's appendix.
"""Stage 8: write docs/data_report.md from the processed files.

Reads data/processed/ plus three small FIRMS metadata files kept in git
(data/raw/firms/request_log.csv, data_availability_*.csv, missing_days_*.csv).
"""
from datetime import date

import numpy as np
import pandas as pd

from helpers import COUNTRIES, DOCS, LAST_MONTH, PROCESSED, RAW, SENSOR_NAMES, SENSORS

FIRMS_DIR = RAW / "firms"
BIG_BOXES = ["MENA", "RUS_KAZ", "AMERICAS", "GULF_GUINEA"]  # always contain persistent flares at night
MISSING_LABEL = {"snpp": "Suomi NPP", "n20": "NOAA-20"}      # satellite names in FIRMS' missing-day list
QUICKTEST = {"snpp": "VIIRS_SNPP_SP", "n20": "VIIRS_NOAA20_SP"}

# thresholds used to flag countries as thin (stated in the report)
MIN_OIL_SITES = 50
MIN_MEDIAN_MONTHLY_DETECTIONS = 50
MAX_ZERO_MONTH_SHARE = 0.10
MIN_NIGHTS = 10          # months with fewer observed nights are counted separately in section 3


def md_table(df, index=False):
    df = df.reset_index() if index else df
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)


def month_ranges(months):
    """['2012-01','2012-02','2012-05'] -> '2012-01..2012-02, 2012-05'"""
    if not months:
        return "none"
    p = sorted(pd.PeriodIndex(months, freq="M"))
    out, start, prev = [], p[0], p[0]
    for m in p[1:]:
        if m != prev + 1:
            out.append(str(start) if start == prev else f"{start}..{prev}")
            start = m
        prev = m
    out.append(str(start) if start == prev else f"{start}..{prev}")
    return ", ".join(out)


def day_ranges(days):
    d = sorted(pd.to_datetime(pd.Series(list(days))).dt.date)
    if not d:
        return []
    out, start, prev = [], d[0], d[0]
    for x in d[1:]:
        if (x - prev).days != 1:
            out.append((start, prev))
            start = x
        prev = x
    out.append((start, prev))
    return out


def fmt_days(days):
    return ", ".join(str(a) if a == b else f"{a}..{b}" for a, b in day_ranges(days)) or "none"


def coverage(m, jk):
    L = ["## 1. Coverage of the country panel (`flares_monthly.csv`)\n"]
    L.append(f"- Months: **{m['month'].min()} to {m['month'].max()}** ({m['month'].nunique()} months); "
             f"rows: **{len(m):,}** ({m['country'].nunique()} countries x {m['month'].nunique()} months).")
    L.append(f"- JODI crude production rows exist for {jk['month'].min()} to {jk['month'].max()}; "
             "later months are empty.")
    L.append("- A month counts for a sensor when it has at least one observed night (section 3).\n")
    rows = m.groupby("country").agg(
        months_snpp=("snpp_nights_observed", lambda s: int((s > 0).sum())),
        months_n20=("n20_nights_observed", lambda s: int((s > 0).sum())),
        months_jodi=("jodi_crude_kbd", lambda s: int(s.notna().sum())),
        months_eia=("eia_crude_kbd", lambda s: int(s.notna().sum())))
    both = (m["snpp_nights_observed"] > 0) & m["jodi_crude_kbd"].notna()
    rows.insert(3, "months_snpp_and_jodi", both.groupby(m["country"]).sum().astype(int))
    rows["last_jodi"] = m[m["jodi_crude_kbd"].notna()].groupby("country")["month"].max()
    L.append(md_table(rows, index=True) + "\n")
    return L


def jodi_gaps(jk):
    L = ["## 2. Months missing from JODI\n"]
    L.append("A month counts as missing when JODI has no numeric KBD value (symbol `-` = 'data not reported'). "
             f"Months after {jk['month'].max()} are not yet published and are not listed per country.\n")
    jg = []
    for c in sorted(COUNTRIES):
        x = jk[(jk["country"] == c)]
        miss_m = x.loc[x["value"].isna(), "month"].tolist()
        m26 = x[x["month"].str.startswith("2026")]
        jg.append({"country": c, "missing_months": len(miss_m),
                   f"missing_in_2026 (of {len(m26)})": int(m26["value"].isna().sum()),
                   "missing ranges": month_ranges(miss_m)})
    L.append(md_table(pd.DataFrame(jg)) + "\n")
    L.append("### 2026 detail (thousand barrels per day; empty = not reported)\n")
    p26 = (jk[jk["month"].str.startswith("2026")]
           .pivot(index="country", columns="month", values="value").round(0).astype("Int64"))
    L.append(md_table(p26, index=True) + "\n")
    codes = (jk[jk["value"].notna()].groupby("country")["assessment_code"]
             .value_counts().unstack(fill_value=0).rename(columns=lambda c: f"code_{c}"))
    L.append("### JODI quality flags on reported KBD values\n")
    L.append("1 = blue (reasonable comparability), 2 = yellow (consult metadata / use with caution), "
             "3 = white (not assessed), 4 = purple (under verification).\n")
    L.append(md_table(codes, index=True) + "\n")
    return L


def observed_nights(obs, rules):
    L = ["## 3. Observed nights\n"]
    L.append("A night is **observed** for a country and sensor when the night's main pass left at least one "
             "night-time FIRMS row (any fire type, any confidence) in the country's observation area: the "
             "1-degree cells holding its oil-upstream flare sites plus their 8 neighbours. Heat on other "
             "nights is not used; a month with no observed night is empty, never 0. FIRMS' missing-day list "
             "is not used (see the check at the end of this section).\n")
    L.append("### Main pass\n")
    L.append("Share of each country's observation-area rows by UTC day relative to the night's date. Where "
             "one day holds at least 95% of the rows it is the main pass; otherwise either day counts.\n")
    r = rules.copy()
    r["sensor"] = r["sensor"].map(SENSOR_NAMES)
    L.append(md_table(r.sort_values(["sensor", "country"])) + "\n")

    L.append("### Coverage\n")
    tab = obs.groupby(["country", "sensor"]).agg(
        first_night=("night_date", "min"), last_night=("night_date", "max"),
        nights=("observed", "size"), observed=("observed", "sum"))
    tab["share_observed"] = (tab["observed"] / tab["nights"]).round(3)
    per_month = obs.groupby(["country", "sensor", "month"])["observed"].sum()
    tab[f"months_under_{MIN_NIGHTS}_nights"] = (per_month < MIN_NIGHTS).groupby(["country", "sensor"]).sum()
    tab["months_with_0_nights"] = (per_month == 0).groupby(["country", "sensor"]).sum()
    tab = tab.reset_index()
    tab["sensor"] = tab["sensor"].map(SENSOR_NAMES)
    L.append(md_table(tab) + "\n")
    L.append("Months are counted from the first to the last month of each sensor's record; the partial "
             "first and last months are included. Unobserved nights are mostly cloud over the whole area "
             "(winter in the Gulf, Kazakhstan and Russia) and the satellite's data gaps.\n")
    cal = (obs.assign(cm=obs["month"].str[5:]).groupby(["sensor", "country", "cm"])["observed"].mean()
           .unstack("cm").round(2))
    cal = cal.loc["snpp"]
    L.append("Share of nights observed by calendar month, Suomi-NPP:\n")
    L.append(md_table(cal, index=True) + "\n")
    return L


def acceptance_check(obs):
    """Compare with the quick test (Kuwait/Saudi box, 2025-01..2026-07, api_data rule)."""
    L = ["### Check against the quick test (Kuwait and Saudi Arabia, 2025-01-01 to 2026-07-31)\n"]
    q = pd.read_csv(PROCESSED / "quicktest_kwt_sau_nights_apidata.csv")
    L.append("The quick test (`code/quicktest_kwt_sau.py`) used one box around both countries "
             "(34.82-55.27 E, 17.26-31.89 N) and counted a night as observed when the main pass had any night "
             "row in that box. Here each country has its own, smaller area.\n")
    rows, diffs = [], []
    for sensor, source in QUICKTEST.items():
        qs = q[q["source"] == source].set_index("night_date")
        for country in ["Kuwait", "Saudi Arabia"]:
            o = obs[(obs["country"] == country) & (obs["sensor"] == sensor)].set_index("night_date")
            o = o.reindex(qs.index)
            a, b = qs["observed"].astype(bool), o["observed"].astype(bool)
            rows.append({"country": country, "sensor": SENSOR_NAMES[sensor], "nights": len(a),
                         "same": int((a == b).sum()), "observed_in_quick_test_only": int((a & ~b).sum()),
                         "observed_here_only": int((~a & b).sum())})
            for n in a.index[a != b]:
                diffs.append({"country": country, "sensor": SENSOR_NAMES[sensor], "night_date": n,
                              "quick_test_box_rows": int(qs.loc[n, "box_night_rows"]),
                              "quick_test_observed": bool(a[n]), "area_rows_here": int(o.loc[n, "night_rows"]),
                              "main_pass_rows_here": int(o.loc[n, "main_pass_rows"])})
    L.append(md_table(pd.DataFrame(rows)) + "\n")
    if diffs:
        d = pd.DataFrame(diffs)
        box_q = q[(q["source"] == "VIIRS_SNPP_SP") & q["observed"]]["box_night_rows"]
        L.append(f"Nights that differ (for scale: the quick-test box had a median of {int(box_q.median())} night "
                 f"rows on observed nights; 1% of nights had fewer than {int(box_q.quantile(0.01))}):\n")
        L.append(md_table(d) + "\n")
    return L


def gap_list_check(daily):
    """FIRMS' missing-day list against what the API actually returned."""
    L = ["### FIRMS' missing-day list against the downloaded data\n"]
    miss = pd.read_csv(sorted(FIRMS_DIR.glob("missing_days_*.csv"))[-1])
    log = pd.read_csv(FIRMS_DIR / "request_log.csv")
    L.append("A UTC day with no rows at all (day or night) in every large box (MENA, RUS_KAZ, AMERICAS, "
             "GULF_GUINEA) had no data; each of these boxes holds persistent flares.\n")
    for sensor, products in SENSORS.items():
        listed = set(pd.to_datetime(miss.loc[miss["satellite"].str.contains(MISSING_LABEL[sensor], regex=False)
                                             & miss["data_type"].eq("SP"), "date"]).dt.date)
        lg = log[log["box"].isin(BIG_BOXES) & log["source"].isin(products)]
        requested = set()
        for r in lg.itertuples():
            requested |= set(pd.date_range(r.start, periods=r.days).date)
        d = daily[daily["box"].isin(BIG_BOXES) & daily["source"].isin(products)]
        have = set(pd.to_datetime(d.loc[d["rows"] > 0, "acq_date"]).dt.date)
        empty = sorted(x for x in requested if x not in have)
        L.append(f"**{SENSOR_NAMES[sensor]}.** FIRMS lists {len(listed)} days with missing standard-processing "
                 f"data: {fmt_days(listed)}.")
        L.append(f"- Listed days that returned rows anyway: {len(listed & have)} ({fmt_days(listed & have)})")
        L.append(f"- Requested days with no rows in any large box: {len(empty)} ({fmt_days(empty)}), "
                 f"of which not on the list: {len(set(empty) - listed)} ({fmt_days(set(empty) - listed)})\n")
    return L


def thin_countries(m, sites):
    L = ["## 4. Countries with too few flare sites or detections (Suomi-NPP)\n"]
    L.append(f"Flags: fewer than {MIN_OIL_SITES} oil-upstream flare sites, a median below "
             f"{MIN_MEDIAN_MONTHLY_DETECTIONS} night detections per month, or more than "
             f"{MAX_ZERO_MONTH_SHARE:.0%} of observed months having zero detections.\n")
    have = m[m["snpp_nights_observed"] > 0]
    oil_sites = sites[sites["oil_upstream"] & sites["in_study"]].groupby("country").size()
    stats = have.groupby("country").agg(
        median_monthly_detections=("snpp_detections", "median"),
        min_monthly_detections=("snpp_detections", "min"),
        zero_months=("snpp_detections", lambda s: int((s == 0).sum())),
        months=("snpp_detections", "size"),
        median_active_sites=("snpp_active_sites", "median"),
        median_frp_per_night_mw=("snpp_frp_per_night_mw", "median"))
    stats.insert(0, "oil_upstream_sites", oil_sites.reindex(stats.index).fillna(0).astype(int))
    stats["zero_month_share"] = (stats["zero_months"] / stats["months"]).round(3)
    stats["median_frp_per_night_mw"] = stats["median_frp_per_night_mw"].round(1)
    cal = (have.assign(cm=have["month"].str[5:]).groupby(["country", "cm"])["snpp_frp_per_night_mw"]
           .mean().unstack())
    stats["lowest_cal_month_vs_mean"] = (cal.min(axis=1) / cal.mean(axis=1)).round(2)
    stats["lowest_cal_month"] = cal.idxmin(axis=1)
    flag = []
    for c, r in stats.iterrows():
        why = []
        if r["oil_upstream_sites"] < MIN_OIL_SITES:
            why.append("few sites")
        if r["median_monthly_detections"] < MIN_MEDIAN_MONTHLY_DETECTIONS:
            why.append("few detections")
        if r["zero_month_share"] > MAX_ZERO_MONTH_SHARE:
            why.append("many zero months")
        flag.append("; ".join(why) or "ok")
    stats["flag"] = flag
    L.append(md_table(stats, index=True) + "\n")
    L.append("`lowest_cal_month_vs_mean` compares the weakest calendar month of FRP per observed night with "
             "the average month.\n")
    L.append("### Seasonal pattern of heat\n")
    L.append("FRP per observed night by calendar month, as % of the country's average month (geometric means of "
             "1 + MW over months with at least 10 observed nights, 2012-2025). Crude output has little seasonality, "
             "but heat does. Likely causes are what the satellite can see - cloud and rain seasons (the Nigerian "
             "low in July-September), winter conditions (Kazakhstan, the United States) and, at high latitudes, "
             "short summer nights in which few overpasses are labelled night (the Russian dip in May-June) - and "
             "possibly some real seasonal flaring. The models therefore remove each country's average "
             "calendar-month pattern from the heat signals, estimated on the training years only "
             "(`code/helpers.py`).\n")
    full = have[(have["snpp_nights_observed"] >= MIN_NIGHTS) & (have["month"] < "2026-01")]
    prof = (full.assign(cm=full["month"].str[5:], lf=np.log1p(full["snpp_frp_per_night_mw"]))
            .groupby(["country", "cm"])["lf"].mean().unstack())
    prof = (np.exp(prof.sub(prof.mean(axis=1), axis=0)) * 100).round(0).astype(int)
    L.append(md_table(prof, index=True) + "\n")
    return L


def sensor_agreement(m):
    L = ["## 5. Suomi-NPP and NOAA-20 on the same months\n"]
    L.append("The two sensors are separate series. Months where both observed at least one night "
             "(2018-04 onward). FRP is per observed night; changes are month-to-month differences in "
             "log FRP per night.\n")
    both = m[(m["snpp_nights_observed"] > 0) & (m["n20_nights_observed"] > 0)].copy()
    rows = []
    for c, g in both.groupby("country"):
        g = g.sort_values("month")
        pos = g[(g["snpp_frp_per_night_mw"] > 0) & (g["n20_frp_per_night_mw"] > 0)]
        ls, ln = np.log(pos["snpp_frp_per_night_mw"]), np.log(pos["n20_frp_per_night_mw"])
        ordinal = pd.PeriodIndex(pos["month"], freq="M").asi8
        consecutive = np.diff(ordinal, prepend=ordinal[0] - 2) == 1     # change from the month before
        ds, dn = ls.diff()[consecutive], ln.diff()[consecutive]
        rows.append({"country": c, "months_both": len(g),
                     "median_n20_vs_snpp_frp": round(float((pos["n20_frp_per_night_mw"] /
                                                            pos["snpp_frp_per_night_mw"]).median()), 2),
                     "corr_log_frp": round(float(ls.corr(ln)), 3),
                     "corr_change_log_frp": round(float(ds.corr(dn)), 3),
                     "corr_detections": round(float(g["snpp_detections"].astype(float)
                                                    .corr(g["n20_detections"].astype(float))), 3),
                     "median_nights_snpp": int(g["snpp_nights_observed"].median()),
                     "median_nights_n20": int(g["n20_nights_observed"].median())})
    L.append(md_table(pd.DataFrame(rows)) + "\n")
    L.append("The two satellites fly in the same orbit, about half an orbit apart, so on a given night they see "
             "the same flares at slightly different times and viewing angles. Levels can therefore differ by a "
             "fairly stable factor, which is one reason the two series are never mixed.\n")
    return L


def sp_vs_nrt(m):
    L = ["## 6. Standard (SP) vs near-real-time (NRT) data\n"]
    L.append("Standard processing (SP) runs to 2026-07-31 for both sensors; near-real-time (NRT) data were "
             "downloaded only for later days, so no day has both and the two cannot be compared on the same "
             "days with the API. Suomi NPP stopped delivering data at 15:40 UTC on 2 November 2026 "
             "(NASA Earthdata notice); NOAA-20 runs to the download day (8 November 2026).\n")
    for sensor in SENSORS:
        tail = m[m["month"] >= "2026-01"].pivot(index="country", columns="month",
                                                values=f"{sensor}_frp_per_night_mw").round(0).astype("Int64")
        L.append(f"FRP per observed night (MW) in 2026, {SENSOR_NAMES[sensor]} (SP to July, NRT from August):\n")
        L.append(md_table(tail, index=True) + "\n")
    return L


def box_check():
    L = ["## 7. Pipeline cross-check (Iraq seen through two boxes)\n"]
    overlap = pd.read_csv(PROCESSED / "firms_box_overlap_check.csv")
    iraq = overlap[overlap["country"] == "Iraq"]
    if len(iraq):
        L.append("Iraq was downloaded twice for Suomi-NPP: through its own box (proof run) and inside the MENA "
                 "box. It lies wholly inside both, so before duplicates are removed the two must agree exactly:\n")
        L.append(md_table(iraq) + "\n")
        L.append("`firms_box_overlap_check.csv` also lists Iran, Kuwait and Saudi Arabia, which are only partly "
                 "inside the IRQ box, and the United States, which is split between the ALASKA and AMERICAS "
                 "boxes; their counts differ by design.\n")
    else:
        L.append("No country was covered by two boxes.\n")
    return L


def eia_vs_jodi(m):
    L = ["## 8. EIA as a second production source\n"]
    L.append("EIA's international series (crude oil including lease condensate, thousand barrels per day) "
             "are estimates, kept in their own column and never used to fill JODI. Where both exist, "
             "levels can differ by definition (condensate, area covered), so compare changes:\n")
    both = m.dropna(subset=["jodi_crude_kbd", "eia_crude_kbd"]).sort_values(["country", "month"])
    both = both.assign(pct_diff=(both["eia_crude_kbd"] / both["jodi_crude_kbd"] - 1) * 100,
                       d_jodi=both.groupby("country")["jodi_crude_kbd"].pct_change(),
                       d_eia=both.groupby("country")["eia_crude_kbd"].pct_change())
    cmp = m.groupby("country").agg(
        eia_months=("eia_crude_kbd", lambda s: int(s.notna().sum())),
        eia_last=("eia_crude_kbd", lambda s: m.loc[s.dropna().index, "month"].max()),
        eia_only_months=("eia_crude_kbd",
                         lambda s: int((s.notna() & m.loc[s.index, "jodi_crude_kbd"].isna()).sum())))
    cmp["both_months"] = both.groupby("country").size().reindex(cmp.index).fillna(0).astype(int)
    cmp["median_pct_eia_vs_jodi"] = both.groupby("country")["pct_diff"].median().round(1)
    cmp["corr_monthly_changes"] = (both.groupby("country")[["d_jodi", "d_eia"]]
                                   .apply(lambda g: g["d_jodi"].corr(g["d_eia"])).round(2))
    L.append(md_table(cmp, index=True) + "\n")
    L.append("Monthly changes are taken between consecutive rows where both sources report, so a change can "
             "span a JODI gap.\n")
    e26 = (m[m["month"].between("2026-01", "2026-12")]
           .pivot(index="country", columns="month", values="eia_crude_kbd").dropna(axis=1, how="all")
           .round(0).astype("Int64"))
    L.append("EIA estimates for 2026 (thousand barrels per day):\n")
    L.append(md_table(e26, index=True) + "\n")
    return L


def us_areas():
    L = ["## 9. US production areas (`flares_monthly_us_areas.csv`)\n"]
    us = pd.read_csv(PROCESSED / "flares_monthly_us_areas.csv")
    us_sites = pd.read_csv(PROCESSED / "flare_sites_us_areas.csv")
    n_sites = us_sites[us_sites["oil_upstream"]].groupby("us_area").size()
    seen = us[us["snpp_nights_observed"] > 0]
    ua = us.groupby("area").agg(
        months_with_eia=("eia_crude_kbd", lambda s: int(s.notna().sum())),
        median_eia_kbd=("eia_crude_kbd", "median"))
    ua["median_monthly_detections"] = seen.groupby("area")["snpp_detections"].median()
    ua["median_frp_per_night_mw"] = seen.groupby("area")["snpp_frp_per_night_mw"].median().round(1)
    ua.insert(0, "oil_upstream_sites", n_sites.reindex(ua.index).fillna(0).astype(int))
    ua["median_eia_kbd"] = ua["median_eia_kbd"].round(0)
    ua["flag"] = ["few sites" if n < MIN_OIL_SITES else "ok" for n in ua["oil_upstream_sites"]]
    L.append(f"{len(us):,} rows: {ua.shape[0]} areas x {us['month'].nunique()} months. Areas are EIA "
             "production areas (states, Federal Offshore--Gulf of America, Federal Offshore PADD 5) "
             "that contain at least one oil-upstream flare site; sites were assigned by `code/06_us_areas.py`. "
             "Areas use the United States' observed nights, so Alaska's midsummer months (no night flag at "
             "the North Slope) show near-zero heat rather than gaps. Detections and FRP below are Suomi-NPP.\n")
    L.append(md_table(ua.sort_values("oil_upstream_sites", ascending=False), index=True) + "\n")
    return L


def main():
    m = pd.read_csv(PROCESSED / "flares_monthly.csv")
    sites = pd.read_csv(PROCESSED / "flare_sites.csv")
    jodi = pd.read_csv(PROCESSED / "jodi_crude_production.csv", keep_default_na=False, na_values=[""])
    jk = jodi[(jodi["unit"] == "KBD") & (jodi["month"] <= LAST_MONTH["jodi"])]     # the months used in the paper
    obs = pd.read_csv(PROCESSED / "firms_observed_nights.csv")
    rules = pd.read_csv(PROCESSED / "firms_main_pass.csv")
    daily = pd.read_csv(PROCESSED / "firms_box_daily_counts.csv")

    L = ["# Data report - Did the oil fields go dark?\n",
         f"Generated {date.today().isoformat()} by `code/08_report.py` from the files in `data/processed/`.\n"]
    L += coverage(m, jk)
    L += jodi_gaps(jk)
    L += observed_nights(obs, rules)
    L += acceptance_check(obs)
    L += gap_list_check(daily)
    L += thin_countries(m, sites)
    L += sensor_agreement(m)
    L += sp_vs_nrt(m)
    L += box_check()
    L += eia_vs_jodi(m)
    L += us_areas()
    (DOCS / "data_report.md").write_text("\n".join(L), encoding="utf-8")
    print("wrote docs/data_report.md")


if __name__ == "__main__":
    main()
