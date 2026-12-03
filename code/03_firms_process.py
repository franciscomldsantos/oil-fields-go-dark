# Co-written by me and Claude Code (Anthropic), to match detections to flare sites; see the paper's appendix.
"""Stage 3: night-time FIRMS detections near flare sites, and which nights were observed.

Suomi-NPP (VIIRS_SNPP_SP, then VIIRS_SNPP_NRT) and NOAA-20 (VIIRS_NOAA20_SP, then
VIIRS_NOAA20_NRT) are processed as two separate series; they are never added together.
Raw files are read one at a time because each holds up to ~2.5 million rows.

1. Detections. Each night detection is matched to its nearest flare site among ALL EOG
   sites (every country), so a detection next to, say, a Qatari flare is not credited to
   Saudi Arabia. It is kept if that site is within 2 km and belongs to a study country or
   the Saudi-Kuwaiti Neutral Zone. Rows seen through two overlapping boxes (IRQ lies inside
   MENA) are kept once.

2. Observed nights. A night with no detection at a country's flares is either a real 0
   (the flares were out) or a night the satellite did not see (a data gap, or cloud over
   the whole area). Each country therefore gets an observation area: every 1-degree cell
   holding one of its oil-upstream flare sites, plus the 8 neighbouring cells. A night is
   observed when the night's main pass left at least one night-time row of any kind (any
   fire type, any confidence) in that area. The area is wider than the flares themselves
   so that a night on which a country's flares really went dark still counts as observed
   (other heat sources nearby are still seen) and is recorded as 0, not as missing.

   The main pass is the UTC day that holds most of a night's rows. VIIRS crosses at about
   01:30 local solar time, so east of about 22.5 E the pass falls on the UTC day before the
   night's date, and west of it on the same UTC day. It is decided per country and sensor
   from the data, not per box (the boxes span up to 157 degrees of longitude). Where
   neither UTC day holds at least 95% of the rows (the crossing falls either side of UTC
   midnight from night to night), either day counts. FIRMS' own missing-day list is not
   used: it wrongly lists May 2026 and misses 2025-07-05..07 and 2025-11-11.

Outputs (data/processed/):
    firms/detections_<sensor>_<year>.csv.gz   night detections near study-country flare sites;
                                              <year> is the UTC year of acquisition. EOG site
                                              attributes are not stored: join flare_sites.csv on site_id.
    firms_observed_nights.csv   one row per country, sensor and night: rows in the observation
                                area, rows from the main pass, observed (True/False)
    firms_main_pass.csv         share of each country's rows on each UTC day, and the main-pass rule
    firms_box_daily_counts.csv  rows per box, source and UTC day (data check)
    firms_box_overlap_check.csv Iraq seen through two boxes (pipeline check)
"""
import gzip
from datetime import timedelta

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from helpers import (FIRMS_BOXES, FIRMS_PROCESSED, FLARE_RADIUS_KM, PROCESSED, RAW, SENSORS,
                     chord_to_km, km_to_chord, sensor_of, to_unit_xyz)

FIRMS_DIR = RAW / "firms"
DEDUP_KEY = ["source", "latitude", "longitude", "acq_date", "acq_time", "satellite"]
OVERLAP_BOX = "IRQ"          # wholly inside MENA: left out of the observation counts so no row counts twice
MAIN_PASS_MIN_SHARE = 0.95   # below this, a country's night pass is split across UTC midnight
NEUTRAL_ZONE = "SAUKWTNZ"
RAW_DTYPES = {"acq_date": str, "acq_time": str, "satellite": str, "confidence": str,
              "version": str, "daynight": str, "type": str}
DET_COLS = ["source", "satellite", "acq_date", "acq_time", "night_date", "latitude", "longitude",
            "frp", "bright_ti4", "bright_ti5", "scan", "track", "confidence", "firms_type", "version",
            "site_id", "site_dist_km"]


def night_date(acq_date, acq_time, lon):
    """Local-solar 'night of' date, labelled by the morning date.

    A night runs from local solar noon to the next local solar noon, so all the
    overpasses of one night (which can straddle UTC midnight, e.g. ~22:30 UTC
    over Iraq) share one date.
    """
    hhmm = acq_time.astype(int)
    utc = pd.to_datetime(acq_date) + pd.to_timedelta(hhmm // 100 * 60 + hhmm % 100, unit="min")
    solar = utc + pd.to_timedelta(lon / 15.0, unit="h")
    return (solar - pd.Timedelta(hours=12)).dt.normalize() + pd.Timedelta(days=1)


def load_sites():
    sites = pd.read_csv(PROCESSED / "flare_sites.csv")
    tree = cKDTree(to_unit_xyz(sites["latitude"], sites["longitude"]))
    return sites, tree


def observation_areas(sites):
    """One row per (country, 1-degree cell): cells holding the country's oil-upstream
    flare sites and their 8 neighbours."""
    oil = sites[sites["in_study"] & sites["oil_upstream"]]
    cells = pd.DataFrame({"country": oil["country"],
                          "clat": np.floor(oil["latitude"]).astype(int),
                          "clon": np.floor(oil["longitude"]).astype(int)}).drop_duplicates()
    blocks = [cells.assign(clat=cells["clat"] + dlat, clon=cells["clon"] + dlon)
              for dlat in (-1, 0, 1) for dlon in (-1, 0, 1)]
    return pd.concat(blocks).drop_duplicates().reset_index(drop=True)


def read_raw(path):
    """One raw FIRMS file -> (night rows, rows per UTC day). (None, None) if FIRMS sent no data."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        if not f.readline():
            return None, None
    df = pd.read_csv(path, dtype=RAW_DTYPES)
    df["is_night"] = df["daynight"].eq("N")
    daily = (df.groupby("acq_date").agg(rows=("is_night", "size"), night_rows=("is_night", "sum"))
             .reset_index())
    night = df[df["is_night"]].drop(columns=["is_night", "instrument", "daynight"]).reset_index(drop=True)
    night["acq_time"] = night["acq_time"].str.zfill(4)
    night["night_date"] = night_date(night["acq_date"], night["acq_time"], night["longitude"])
    return night, daily


def area_counts(night, areas):
    """Night rows per country observation area, night and lag (night date minus UTC day: 0 or 1)."""
    cells = pd.DataFrame({
        "clat": np.floor(night["latitude"]).astype(int),
        "clon": np.floor(night["longitude"]).astype(int),
        "night_date": night["night_date"],
        "lag": (night["night_date"] - pd.to_datetime(night["acq_date"])).dt.days,
    })
    per_cell = cells.groupby(["clat", "clon", "night_date", "lag"]).size().rename("rows").reset_index()
    per_area = per_cell.merge(areas, on=["clat", "clon"])
    return per_area.groupby(["country", "night_date", "lag"])["rows"].sum().reset_index()


def match_to_sites(night, sites, tree):
    """Night rows whose nearest flare site (any country) is within 2 km and belongs to a
    study country or the Neutral Zone."""
    dist, idx = tree.query(to_unit_xyz(night["latitude"], night["longitude"]),
                           distance_upper_bound=km_to_chord(FLARE_RADIUS_KM))
    keep = np.isfinite(dist)
    det = night[keep].reset_index(drop=True)
    site = sites.iloc[idx[keep]].reset_index(drop=True)
    det["site_id"] = site["site_id"]
    det["site_dist_km"] = chord_to_km(dist[keep]).round(3)
    det["country"] = site["country"]           # for the box cross-check only; not written out
    wanted = (site["in_study"] | site["iso3"].eq(NEUTRAL_ZONE)).to_numpy()
    return det[wanted]


def expected_files():
    """Every box/source/year file the download should have produced (02_firms_download.py)."""
    avail = pd.read_csv(sorted(FIRMS_DIR.glob("data_availability_*.csv"))[-1]).set_index("data_id")
    files = []
    for sensor, products in SENSORS.items():
        boxes = [b for b in FIRMS_BOXES if sensor == "snpp" or b != OVERLAP_BOX]   # NOAA-20 skipped IRQ
        for source in products:
            first, last = (int(avail.loc[source, c][:4]) for c in ("min_date", "max_date"))
            files += [FIRMS_DIR / box / f"{source}_{y}.csv.gz" for box in boxes for y in range(first, last + 1)]
    return files


def requested_days(sensor):
    """First and last UTC day requested from FIRMS for a sensor (any box, SP or NRT)."""
    log = pd.read_csv(FIRMS_DIR / "request_log.csv")
    log = log[log["source"].isin(SENSORS[sensor])]
    start = pd.to_datetime(log["start"])
    return start.min(), (start + pd.to_timedelta(log["days"] - 1, unit="D")).max()


def main_pass_rules(counts):
    """Per country and sensor: share of observation-area rows on each UTC day, and the rule."""
    by_lag = counts.groupby(["country", "sensor", "lag"])["rows"].sum().unstack("lag", fill_value=0)
    total = by_lag.sum(axis=1)
    out = pd.DataFrame({"area_night_rows": total,
                        "share_same_utc_day": (by_lag.get(0, 0) / total).round(4),
                        "share_previous_utc_day": (by_lag.get(1, 0) / total).round(4)})
    out["main_pass"] = np.select(
        [out["share_previous_utc_day"] >= MAIN_PASS_MIN_SHARE, out["share_same_utc_day"] >= MAIN_PASS_MIN_SHARE],
        ["previous UTC day", "same UTC day"], default="either UTC day")
    return out.reset_index()


def observed_nights(counts, rules):
    """One row per country, sensor and night (every night of the sensor's record)."""
    tables = []
    for rule in rules.itertuples():
        g = counts[(counts["country"] == rule.country) & (counts["sensor"] == rule.sensor)]
        if rule.main_pass == "previous UTC day":
            main = g[g["lag"] == 1]
        elif rule.main_pass == "same UTC day":
            main = g[g["lag"] == 0]
        else:
            main = g
        first, last = requested_days(rule.sensor)
        # the last requested UTC day can hold the main pass of the night after it
        nights = pd.date_range(first, last + timedelta(days=1), name="night_date")
        t = pd.DataFrame({
            "night_rows": g.groupby("night_date")["rows"].sum().reindex(nights, fill_value=0),
            "main_pass_rows": main.groupby("night_date")["rows"].sum().reindex(nights, fill_value=0),
        }).reset_index()
        t.insert(0, "sensor", rule.sensor)
        t.insert(0, "country", rule.country)
        tables.append(t)
    out = pd.concat(tables, ignore_index=True)
    out["observed"] = out["main_pass_rows"] > 0
    out["month"] = out["night_date"].dt.strftime("%Y-%m")
    out["night_date"] = out["night_date"].dt.date
    return out[["country", "sensor", "night_date", "month", "night_rows", "main_pass_rows", "observed"]]


def main():
    missing = [p for p in expected_files() if not p.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} FIRMS files not downloaded yet (first: "
                         f"{missing[0].relative_to(RAW)}). Run 02_firms_download.py to finish.")
    sites, tree = load_sites()
    areas = observation_areas(sites)
    FIRMS_PROCESSED.mkdir(parents=True, exist_ok=True)

    # group the raw files by sensor and year, so that each output file is built from all boxes at once
    batches = {}
    for path in expected_files():
        source, year = path.name.replace(".csv.gz", "").rsplit("_", 1)
        batches.setdefault((sensor_of(source), int(year)), []).append(path)

    counts, daily, overlap, summary = [], [], [], []
    for (sensor, year), paths in sorted(batches.items()):
        parts = []
        for path in sorted(paths):
            box, source = path.parent.name, path.name.replace(".csv.gz", "").rsplit("_", 1)[0]
            night, day_counts = read_raw(path)
            if night is None:
                print(f"{box:12s} {path.name:30s} no data", flush=True)
                continue
            daily.append(day_counts.assign(box=box, source=source))
            if box != OVERLAP_BOX:
                counts.append(area_counts(night, areas).assign(sensor=sensor))
            det = match_to_sites(night, sites, tree).assign(source=source, box=box)
            parts.append(det)
            print(f"{box:12s} {path.name:30s} night rows {len(night):>9,}  kept {len(det):>8,}", flush=True)
            del night

        det = pd.concat(parts, ignore_index=True)
        # cross-check: Iraq lies wholly inside both IRQ and MENA, so its detections must match
        # exactly; other countries listed are only partly inside IRQ, or split between boxes (US)
        two_boxes = det.groupby("country")["box"].nunique().loc[lambda s: s > 1].index
        overlap.append(det[det["country"].isin(two_boxes)]
                       .groupby(["country", "box", "source"])
                       .agg(detections=("frp", "size"), frp_sum=("frp", "sum")).reset_index())
        before = len(det)
        det = det.drop_duplicates(DEDUP_KEY, keep="first")
        det = det.rename(columns={"type": "firms_type"}).reindex(columns=DET_COLS)
        det["night_date"] = det["night_date"].dt.date
        det = det.sort_values(["source", "acq_date", "acq_time", "latitude", "longitude"])
        out = FIRMS_PROCESSED / f"detections_{sensor}_{year}.csv.gz"
        det.to_csv(out, index=False, compression="gzip")
        summary.append({"sensor": sensor, "year": year, "detections": len(det),
                        "dropped_box_duplicates": before - len(det), "mb": round(out.stat().st_size / 1e6, 1)})
        print(f"== {out.name}: {len(det):,} detections ({before - len(det):,} box duplicates dropped), "
              f"{summary[-1]['mb']} MB", flush=True)
        del det, parts

    pd.concat(daily, ignore_index=True)[["box", "source", "acq_date", "rows", "night_rows"]] \
        .sort_values(["box", "source", "acq_date"]).to_csv(PROCESSED / "firms_box_daily_counts.csv", index=False)
    check = pd.concat(overlap).groupby(["country", "box", "source"]).sum().round(2).reset_index()
    check.to_csv(PROCESSED / "firms_box_overlap_check.csv", index=False)
    print("same country seen through two boxes (before duplicates are dropped; should match):")
    print(check.to_string(index=False))

    counts = (pd.concat(counts, ignore_index=True)
              .groupby(["country", "sensor", "night_date", "lag"])["rows"].sum().reset_index())
    rules = main_pass_rules(counts)
    rules.to_csv(PROCESSED / "firms_main_pass.csv", index=False)
    print("main pass per country and sensor:")
    print(rules.to_string(index=False))
    obs = observed_nights(counts, rules)
    obs.to_csv(PROCESSED / "firms_observed_nights.csv", index=False)
    print("observed nights per country and sensor:")
    print(obs.groupby(["country", "sensor"])["observed"].agg(["size", "sum"]).to_string())
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    main()
