# Co-written by me and Claude Code (Anthropic), to run the Kuwait-Saudi quick test; see the paper's appendix.
"""Quick test: Kuwait and Saudi Arabia, January 2025 to today, two sensors kept apart.

Downloads FIRMS VIIRS detections for one small box around the Kuwaiti and Saudi
oil-upstream flare sites, from Suomi-NPP standard processing (VIIRS_SNPP_SP) and,
as a separate series, NOAA-20 standard processing (VIIRS_NOAA20_SP). The two
series are never summed. Raw files go to data/raw/firms_quicktest/ (one gzip CSV
per sensor and month, so an interrupted run resumes at the month it stopped in);
the full-run folder data/raw/firms/ is not touched.

Nights: a detection belongs to the local night labelled by its morning date
(same rule as 03_firms_process.py). Over this box the night overpass runs from
about 21:00 UTC on the previous day to 01:00 UTC, so night N is counted as
observed only if (a) both UTC days N-1 and N were downloaded, (b) FIRMS does not
list UTC day N-1 (the main pass) as missing for that satellite and (c) the box
has at least one night detection from that main pass. --night-rule api_data
drops (b), because FIRMS lists all of May 2026 as missing for Suomi-NPP while the
API returns a full month of Suomi-NPP data for it. Detections on nights that are
not observed are dropped, and a month with no observed night has empty
satellite columns (never 0).

Outputs:
    data/processed/quicktest_kwt_sau_monthly.csv
    data/processed/quicktest_kwt_sau_changes.csv
    data/processed/quicktest_kwt_sau_detections.csv.gz
    data/processed/quicktest_kwt_sau_nights.csv
"""
import argparse
import csv
import gzip
import importlib
import math
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

from helpers import FLARE_RADIUS_KM, PROCESSED, RAW, chord_to_km, get_firms_key, km_to_chord, to_unit_xyz

dl = importlib.import_module("02_firms_download")
proc = importlib.import_module("03_firms_process")

QT_DIR = RAW / "firms_quicktest"
BOX_NAME = "KWT_SAU"
LOG = QT_DIR / "request_log.csv"
ISO3 = {"KWT": "Kuwait", "SAU": "Saudi Arabia"}
SOURCES = {"VIIRS_SNPP_SP": "Suomi-NPP", "VIIRS_NOAA20_SP": "NOAA-20"}
MISSING_LABEL = {"VIIRS_SNPP_SP": "Suomi NPP", "VIIRS_NOAA20_SP": "NOAA-20"}
FIRST_NIGHT = date(2025, 1, 1)
BASE, TARGETS = "2026-02", ["2026-03", "2026-04", "2026-07"]
MARGIN_DEG = 0.05


def quicktest_box(sites):
    """Smallest box (2 decimals) around Kuwaiti + Saudi oil-upstream sites, plus 0.05 deg."""
    s = sites[sites["iso3"].isin(ISO3) & sites["oil_upstream"]]
    return (math.floor((s["longitude"].min() - MARGIN_DEG) * 100) / 100,
            math.floor((s["latitude"].min() - MARGIN_DEG) * 100) / 100,
            math.ceil((s["longitude"].max() + MARGIN_DEG) * 100) / 100,
            math.ceil((s["latitude"].max() + MARGIN_DEG) * 100) / 100)


def month_spans(first, last):
    d = first
    while d <= last:
        nxt = (d.replace(day=1) + timedelta(days=32)).replace(day=1)
        end = min(last, nxt - timedelta(days=1))
        yield d, end
        d = end + timedelta(days=1)


def log_request(row):
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def download_span(firms, source, box, first, last):
    out = QT_DIR / BOX_NAME / f"{source}_{first.isoformat()}_{last.isoformat()}.csv.gz"
    if out.exists():
        return "exists"
    header, body, d = None, [], first
    while d <= last:
        n = min(dl.MAX_DAYS, (last - d).days + 1)
        text = firms.area(source, box, d, n)
        lines = text.splitlines()
        if lines:
            if header is None:
                header = lines[0]
            elif lines[0] != header:
                raise RuntimeError(f"Column header changed in {source} {d}: {lines[0]}")
            body.extend(lines[1:])
        log_request({"retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                     "box": BOX_NAME, "source": source, "start": d.isoformat(), "days": n,
                     "empty_body": text == "", "rows": max(len(lines) - 1, 0)})
        d += timedelta(days=n)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as f:
        if header is not None:
            f.write(header + "\n" + "\n".join(body) + ("\n" if body else ""))
    tmp.replace(out)
    return f"{len(body):,} rows"


def load_raw(source):
    parts = []
    for p in sorted((QT_DIR / BOX_NAME).glob(f"{source}_*.csv.gz")):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            if not f.readline():
                continue
        parts.append(pd.read_csv(p, dtype={"acq_time": str, "version": str, "confidence": str}))
    return pd.concat(parts, ignore_index=True)


def nights_table(source, raw, utc_first, utc_last, missing, rule):
    """One row per candidate night with the observed flag and the reasons behind it.

    The main pass is the UTC day holding most of a night's rows (found from the data;
    over this box it is the day before the night date). A night whose main pass has no
    rows is not observed even if a few rows from just after UTC midnight exist.

    rule 'gap_list': observed = main pass not on FIRMS' missing-day list AND main-pass rows > 0.
    rule 'api_data': observed = main-pass rows > 0 (ignores the list; it lists May 2026 for
    Suomi-NPP although the API returns a full month of Suomi-NPP data for it).
    """
    night = raw[raw["daynight"] == "N"]
    lag = (pd.to_datetime(night["night_date"]) - pd.to_datetime(night["acq_date"])).dt.days
    main_lag = int(lag.mode()[0])
    per_night = night.groupby("night_date").size()
    per_main = night[lag == main_lag].groupby("night_date").size()
    listed = set(pd.to_datetime(missing.loc[missing["satellite"].str.contains(MISSING_LABEL[source], regex=False),
                                            "date"]).dt.date)
    rows = []
    for n in pd.date_range(utc_first + timedelta(days=1), utc_last).date:
        main_pass_listed_missing = (n - timedelta(days=main_lag)) in listed
        main_rows = int(per_main.get(n, 0))
        rows.append({"source": source, "night_date": n, "month": n.strftime("%Y-%m"),
                     "box_night_rows": int(per_night.get(n, 0)), "main_pass_rows": main_rows,
                     "main_pass_listed_missing": main_pass_listed_missing,
                     "observed": main_rows > 0 and (rule == "api_data" or not main_pass_listed_missing)})
    return pd.DataFrame(rows)


def match_to_sites(night, sites, tree):
    dist, idx = tree.query(to_unit_xyz(night["latitude"], night["longitude"]),
                           distance_upper_bound=km_to_chord(FLARE_RADIUS_KM))
    keep = np.isfinite(dist)
    out = night[keep].reset_index(drop=True)
    s = sites.iloc[idx[keep]].reset_index(drop=True)
    out["site_dist_km"] = chord_to_km(dist[keep]).round(3)
    for c in ["site_id", "iso3", "segment", "type", "oil_upstream"]:
        out[c] = s[c]
    return out[out["iso3"].isin(ISO3) & out["oil_upstream"]].copy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--process-only", action="store_true", help="skip the download step")
    ap.add_argument("--night-rule", choices=["gap_list", "api_data"], default="gap_list",
                    help="how to decide that a night was observed (see nights_table)")
    args = ap.parse_args()
    suffix = "" if args.night_rule == "gap_list" else "_apidata"
    QT_DIR.mkdir(parents=True, exist_ok=True)
    sites, tree = proc.load_sites()
    box = quicktest_box(sites)
    print(f"box {BOX_NAME} (west, south, east, north): {box}")

    today = datetime.now(timezone.utc).date()
    avail_files = sorted(QT_DIR.glob("data_availability_*.csv"))
    firms = None
    if not args.process_only:
        firms = dl.Firms(get_firms_key())
        text = firms.availability()
        (QT_DIR / f"data_availability_{today:%Y%m%d}.csv").write_text(text, encoding="utf-8")
        dl.FIRMS_DIR = QT_DIR                      # save FIRMS' missing-day list here, not in data/raw/firms
        dl.save_missing_days(today)
        avail_files = sorted(QT_DIR.glob("data_availability_*.csv"))
    avail = pd.read_csv(avail_files[-1]).set_index("data_id")
    missing = pd.read_csv(sorted(QT_DIR.glob("missing_days_*.csv"))[-1])
    missing = missing[missing["data_type"] == "SP"]

    ranges = {}
    for source in SOURCES:
        if source not in avail.index:
            print(f"{source}: not offered by the API - skipped")
            continue
        a, b = date.fromisoformat(avail.loc[source, "min_date"]), date.fromisoformat(avail.loc[source, "max_date"])
        first, last = max(a, FIRST_NIGHT - timedelta(days=1)), min(b, today)
        ranges[source] = (first, last)
        print(f"{source}: API has {a} .. {b}; requesting UTC days {first} .. {last}")
        if firms is not None:
            for s0, s1 in month_spans(first, last):
                res = download_span(firms, source, box, s0, s1)
                if res != "exists":
                    print(f"  {source} {s0} .. {s1}: {res}", flush=True)

    # --- process -------------------------------------------------------------
    jodi = pd.read_csv(PROCESSED / "jodi_crude_production.csv", keep_default_na=False, na_values=[""])
    jodi = jodi[(jodi["unit"] == "KBD") & jodi["country"].isin(ISO3.values())]
    months = pd.period_range(FIRST_NIGHT, today, freq="M").strftime("%Y-%m")
    monthly, nights_all, det_all = [], [], []
    for source, (utc_first, utc_last) in ranges.items():
        raw = load_raw(source)
        raw["acq_time"] = raw["acq_time"].str.zfill(4)
        raw["night_date"] = proc.night_date(raw["acq_date"], raw["acq_time"], raw["longitude"]).dt.date
        nights = nights_table(source, raw, utc_first, utc_last, missing, args.night_rule)
        nights_all.append(nights)
        observed = set(nights.loc[nights["observed"], "night_date"])

        det = match_to_sites(raw[raw["daynight"] == "N"], sites, tree)
        dropped = (~det["night_date"].isin(observed)).sum()
        det = det[det["night_date"].isin(observed)].copy()
        det["month"] = pd.to_datetime(det["night_date"]).dt.strftime("%Y-%m")
        det["country"] = det["iso3"].map(ISO3)
        det["source"] = source
        det_all.append(det)
        print(f"{source}: {len(det):,} night detections at Kuwaiti/Saudi oil-upstream sites "
              f"({dropped} dropped because their night is not fully observed)")

        days_obs = nights[nights["observed"]].groupby("month").size().reindex(months, fill_value=0)
        for iso, country in ISO3.items():
            g = det[det["iso3"] == iso].groupby("month")
            agg = pd.DataFrame({"frp_sum": g["frp"].sum(), "detections": g.size(),
                                "active_sites": g["site_id"].nunique()}).reindex(months)
            for m in months:
                n_obs = int(days_obs[m])
                row = {"country": country, "sensor": SOURCES[source], "source": source, "month": m,
                       "days_observed": n_obs}
                if n_obs > 0:                      # observed month: no detections is a real 0
                    frp = agg.loc[m, "frp_sum"] if pd.notna(agg.loc[m, "frp_sum"]) else 0.0
                    row["frp_per_observed_day_mw"] = round(frp / n_obs, 2)
                    row["detections"] = int(agg.loc[m, "detections"]) if pd.notna(agg.loc[m, "detections"]) else 0
                    row["active_sites"] = int(agg.loc[m, "active_sites"]) if pd.notna(agg.loc[m, "active_sites"]) else 0
                monthly.append(row)

    out = pd.DataFrame(monthly)
    out = out.merge(jodi[["country", "month", "value", "assessment_code"]]
                    .rename(columns={"value": "jodi_crude_kbd", "assessment_code": "jodi_assessment_code"}),
                    on=["country", "month"], how="left")
    cols = ["country", "sensor", "source", "month", "frp_per_observed_day_mw", "detections",
            "active_sites", "days_observed", "jodi_crude_kbd", "jodi_assessment_code"]
    out = out.reindex(columns=cols)
    for c in ["detections", "active_sites", "jodi_assessment_code"]:
        out[c] = out[c].astype("Int64")
    out.to_csv(PROCESSED / f"quicktest_kwt_sau_monthly{suffix}.csv", index=False)
    pd.concat(nights_all).to_csv(PROCESSED / f"quicktest_kwt_sau_nights{suffix}.csv", index=False)
    pd.concat(det_all).to_csv(PROCESSED / f"quicktest_kwt_sau_detections{suffix}.csv.gz", index=False,
                              compression="gzip")

    # --- percentage changes from February 2026 ----------------------------------
    metrics = ["frp_per_observed_day_mw", "detections", "active_sites", "days_observed", "jodi_crude_kbd"]
    ch = []
    for (country, sensor), g in out.groupby(["country", "sensor"], sort=False):
        g = g.set_index("month")
        for metric in metrics:
            row = {"country": country, "sensor": sensor, "metric": metric, f"{BASE}": g.loc[BASE, metric]}
            for t in TARGETS:
                b, v = g.loc[BASE, metric], g.loc[t, metric]
                row[t] = v
                row[f"pct_change_{BASE}_to_{t}"] = (round((v / b - 1) * 100, 1)
                                                     if pd.notna(b) and pd.notna(v) and b != 0 else None)
            ch.append(row)
    ch = pd.DataFrame(ch)
    ch.to_csv(PROCESSED / f"quicktest_kwt_sau_changes{suffix}.csv", index=False)
    print(f"wrote data/processed/quicktest_kwt_sau_{{monthly,changes,nights,detections}}{suffix}")


if __name__ == "__main__":
    main()
