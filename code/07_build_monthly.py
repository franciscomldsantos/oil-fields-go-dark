# Co-written by me and Claude Code (Anthropic), to build the monthly panels; see the paper's appendix.
"""Stage 7: monthly panels, built from data/processed/ only (no raw FIRMS files needed).

    data/processed/flares_monthly.csv           one row per study country and month
    data/processed/flares_monthly_us_areas.csv  one row per EIA US production area and month

Heat columns come in two sets, one per sensor, which are never added or averaged:
snpp_* (Suomi-NPP, SP then NRT; the main series) and n20_* (NOAA-20, from 2018-04; the
check series). They use night detections at oil-upstream flare sites (EOG upstream
sites not classed as gas fields) on observed nights only (stage 3's observation table):

    <sensor>_nights_observed        nights in the month that the satellite observed
    <sensor>_frp_sum_mw             sum of fire radiative power, MW
    <sensor>_detections             number of detections
    <sensor>_active_sites           distinct oil-upstream sites with at least one detection
    <sensor>_nights_with_detection  observed nights with at least one detection
    <sensor>_frp_per_night_mw       frp_sum_mw / nights_observed
    <sensor>_nrt_share              share of detections from the near-real-time product

A sensor-month with no observed night has all its heat columns empty except
nights_observed (0); an observed month with no detection has real zeros. Nothing is
interpolated. Production columns come from separate sources and are never combined:
JODI (official national data, with its quality flag) and EIA (estimates; for US areas,
EIA's official state statistics). Oil prices stay in their own files.

US areas use the United States' observed nights: the main pass falls on the same UTC
day everywhere in the US, and data gaps cover whole UTC days.

Production data are kept up to the last month of the files used for the paper
(helpers.LAST_MONTH), so a later download, which brings newer months, gives the same panel.
"""
import numpy as np
import pandas as pd

from helpers import (COUNTRIES, FIRMS_PROCESSED, FLARE_RADIUS_KM, LAST_MONTH, PROCESSED, SENSORS, chord_to_km,
                     sensor_of, to_unit_xyz)

HEAT = ["nights_observed", "frp_sum_mw", "detections", "active_sites", "nights_with_detection",
        "frp_per_night_mw", "nrt_share"]
COUNTS = ["frp_sum_mw", "detections", "active_sites", "nights_with_detection"]


def load_sites():
    """Site attributes from stage 1, plus the EIA area of US sites from stage 6."""
    sites = pd.read_csv(PROCESSED / "flare_sites.csv",
                        usecols=["site_id", "country", "latitude", "longitude", "oil_upstream", "in_study"])
    us = pd.read_csv(PROCESSED / "flare_sites_us_areas.csv", usecols=["site_id", "us_area"])
    return sites.merge(us, on="site_id", how="left")


def check_sites(det, sites_used):
    """Stop if flare_sites.csv no longer matches the detection files (site_id is assigned by
    01_flare_sites.py; it would shift if EOG changed its files)."""
    if det["site_lat"].isna().any():
        raise SystemExit("detections refer to site_ids missing from flare_sites.csv - "
                         "rerun 01_flare_sites.py with the EOG files listed in docs/download_manifest.csv")
    chord = ((to_unit_xyz(det["latitude"], det["longitude"]) -
              to_unit_xyz(det["site_lat"], det["site_lon"])) ** 2).sum(axis=1) ** 0.5
    worst = chord_to_km(chord).max()
    if worst > FLARE_RADIUS_KM + 0.01:
        raise SystemExit(f"a detection lies {worst:.1f} km from its flare site: flare_sites.csv does not "
                         "match the detection files (EOG files changed?) - see docs/data_notes.md")
    sites_used.update(det["site_id"].unique())


def heat_tables(sites, observed):
    """Per sensor: site-month sums and unit-night lists, on observed nights only."""
    info = sites.rename(columns={"latitude": "site_lat", "longitude": "site_lon"})
    files = sorted(FIRMS_PROCESSED.glob("detections_*.csv.gz"))
    if not files:
        raise SystemExit("no files in data/processed/firms/ - run 03_firms_process.py (or restore them from git)")
    site_month, unit_nights, sites_used, dropped = [], [], set(), 0
    for f in files:
        det = pd.read_csv(f, usecols=["source", "night_date", "latitude", "longitude", "frp", "site_id"])
        det = det.merge(info, on="site_id", how="left", validate="many_to_one")
        check_sites(det, sites_used)
        det = det[det["oil_upstream"] & det["in_study"]].copy()
        det["sensor"] = det["source"].map(sensor_of)
        n = len(det)
        det = det.merge(observed, on=["country", "sensor", "night_date"])   # observed nights only
        dropped += n - len(det)
        det["month"] = det["night_date"].str[:7]
        det["nrt"] = det["source"].str.endswith("_NRT")
        site_month.append(det.groupby(["sensor", "country", "us_area", "site_id", "month"], dropna=False)
                          .agg(frp_sum_mw=("frp", "sum"), detections=("frp", "size"),
                               nrt_detections=("nrt", "sum")).reset_index())
        unit_nights.append(det[["sensor", "country", "us_area", "month", "night_date"]].drop_duplicates())
        print(f"{f.name}: {n:,} oil-upstream detections at study-country sites", flush=True)
    print(f"dropped {dropped:,} detections made on nights not observed (stage 3 observation table)")
    site_month = pd.concat(site_month, ignore_index=True)
    # a month can span two files (night of 1 January), so add up again
    site_month = (site_month.groupby(["sensor", "country", "us_area", "site_id", "month"], dropna=False)
                  .sum().reset_index())
    return site_month, pd.concat(unit_nights, ignore_index=True).drop_duplicates()


def panel(site_month, unit_nights, nights_obs, unit, units, months):
    """Heat columns on a full unit x month grid, wide by sensor."""
    sm = site_month.dropna(subset=[unit])
    agg = sm.groupby(["sensor", unit, "month"]).agg(
        frp_sum_mw=("frp_sum_mw", "sum"), detections=("detections", "sum"),
        nrt_detections=("nrt_detections", "sum"), active_sites=("site_id", "nunique"))
    agg["nights_with_detection"] = (unit_nights.dropna(subset=[unit])
                                    .groupby(["sensor", unit, "month"])["night_date"].nunique())
    grid = pd.MultiIndex.from_product([list(SENSORS), units, months], names=["sensor", unit, "month"])
    out = agg.reindex(grid)
    out["nights_observed"] = nights_obs.reindex(grid).fillna(0).astype(int)
    observed = out["nights_observed"] > 0
    counts = COUNTS + ["nrt_detections"]
    out[counts] = out[counts].fillna(0)          # observed but nothing detected: a real 0
    out.loc[~observed, counts] = np.nan          # not observed at all: missing, never 0
    out["frp_sum_mw"] = out["frp_sum_mw"].round(2)
    out["frp_per_night_mw"] = (out["frp_sum_mw"] / out["nights_observed"]).where(observed).round(3)
    out["nrt_share"] = (out["nrt_detections"] / out["detections"]).where(out["detections"] > 0).round(4)
    for c in ["detections", "active_sites", "nights_with_detection"]:
        out[c] = out[c].astype("Int64")
    wide = out[HEAT].unstack("sensor")
    wide.columns = [f"{s}_{c}" for c, s in wide.columns]
    order = [f"{s}_{c}" for s in SENSORS for c in HEAT]
    return wide[order].reset_index()


def main():
    sites = load_sites()
    obs = pd.read_csv(PROCESSED / "firms_observed_nights.csv")
    observed = obs.loc[obs["observed"], ["country", "sensor", "night_date"]]
    site_month, unit_nights = heat_tables(sites, observed)
    months = pd.period_range("2012-01", obs["month"].max(), freq="M").strftime("%Y-%m").tolist()

    # --- country panel -----------------------------------------------------------------
    nights_obs = obs[obs["observed"]].groupby(["sensor", "country", "month"]).size()
    out = panel(site_month, unit_nights, nights_obs, "country", sorted(COUNTRIES), months)
    jodi = pd.read_csv(PROCESSED / "jodi_crude_production.csv", keep_default_na=False, na_values=[""])
    jodi = jodi[(jodi["unit"] == "KBD") & (jodi["month"] <= LAST_MONTH["jodi"])]
    jodi = jodi[["country", "month", "value", "assessment_code"]].rename(
        columns={"value": "jodi_crude_kbd", "assessment_code": "jodi_assessment_code"})
    jodi.loc[jodi["jodi_crude_kbd"].isna(), "jodi_assessment_code"] = pd.NA
    eia = pd.read_csv(PROCESSED / "eia_intl_crude_production.csv")
    eia = eia[eia["month"] <= LAST_MONTH["eia_intl"]][["country", "month", "eia_crude_production_kbd"]]
    eia = eia.rename(columns={"eia_crude_production_kbd": "eia_crude_kbd"})
    out = out.merge(jodi, on=["country", "month"], how="left").merge(eia, on=["country", "month"], how="left")
    out["jodi_assessment_code"] = out["jodi_assessment_code"].astype("Int64")
    out = out.sort_values(["country", "month"])
    out.to_csv(PROCESSED / "flares_monthly.csv", index=False)
    print(f"countries: {len(out):,} rows, {out['month'].min()} .. {out['month'].max()}")
    print(out.groupby("country")[["snpp_nights_observed", "n20_nights_observed"]]
          .apply(lambda g: (g > 0).sum()).rename(columns=lambda c: c.replace("nights_observed", "months")).to_string())

    # --- US production-area panel ------------------------------------------------------
    us_eia = pd.read_csv(PROCESSED / "eia_us_area_crude_production.csv")
    us_eia = us_eia[us_eia["area_type"].isin(["state", "federal_offshore"]) & (us_eia["month"] <= LAST_MONTH["eia_us"])]
    us_oil = sites[sites["oil_upstream"] & sites["country"].eq("United States")]
    areas = sorted(set(us_oil["us_area"].dropna()) & set(us_eia["area"]))
    us_nights = obs[obs["observed"] & obs["country"].eq("United States")]
    us_nights = pd.concat([us_nights.assign(us_area=a) for a in areas])
    nights_obs = us_nights.groupby(["sensor", "us_area", "month"]).size()
    us_out = panel(site_month, unit_nights, nights_obs, "us_area", areas, months)
    us_out = us_out.rename(columns={"us_area": "area"}).merge(
        us_eia[["area", "month", "eia_crude_production_kbd"]].rename(
            columns={"eia_crude_production_kbd": "eia_crude_kbd"}), on=["area", "month"], how="left")
    us_out = us_out.sort_values(["area", "month"])
    us_out.to_csv(PROCESSED / "flares_monthly_us_areas.csv", index=False)
    print(f"US areas: {len(us_out):,} rows ({len(areas)} areas with oil-upstream flare sites and an EIA series)")


if __name__ == "__main__":
    main()
