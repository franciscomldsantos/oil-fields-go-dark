# Co-written by me and Claude Code (Anthropic), to download the EIA data; see the paper's appendix.
"""Stage 5: EIA data - a second production source, US state production, oil prices.

Source: EIA bulk download files (no API key needed), listed at
https://www.eia.gov/opendata/bulkfiles.php. Each file holds one JSON series per line.

    data/raw/eia/INTL.zip   International Energy Statistics
    data/raw/eia/PET.zip    Petroleum and other liquids (United States)

Outputs (data/processed/):
    eia_intl_crude_production.csv      15 study countries, monthly, thousand barrels/day.
                                       EIA estimates ("crude oil including lease condensate"),
                                       kept apart from JODI - never used to fill JODI gaps.
    eia_us_area_crude_production.csv   US states, federal offshore areas, PADDs and the US total,
                                       monthly, thousand barrels/day (EIA official statistics).
    oil_prices_daily.csv               Brent and WTI spot prices, USD/barrel
    oil_prices_monthly.csv             EIA's monthly averages of the same series
Every row keeps its EIA series id and the series' copyright field. The production
series say copyright "None" (public domain); the price series say "Thomson-Reuters",
so the price files must not be published in the repository (see docs/sources.md).
"""
import io
import json
import re
import zipfile

import pandas as pd

from helpers import COUNTRIES, PROCESSED, RAW, download, ensure_dirs

EIA_DIR = RAW / "eia"
BULK = {
    "INTL": "https://www.eia.gov/opendata/bulk/INTL.zip",
    "PET": "https://www.eia.gov/opendata/bulk/PET.zip",
}
# crude oil including lease condensate, production, thousand barrels per day, monthly
INTL_IDS = {f"INTL.57-1-{c['iso3']}-TBPD.M": name for name, c in COUNTRIES.items()}
PRICE_IDS = {"PET.RBRTE.D": "brent_usd_bbl", "PET.RWTC.D": "wti_usd_bbl",
             "PET.RBRTE.M": "brent_usd_bbl", "PET.RWTC.M": "wti_usd_bbl"}
AREA_RE = re.compile(r"^(?P<area>.+) Field Production of Crude Oil, Monthly$")
SERIES_ID_RE = re.compile(r'"series_id":"([^"]+)"')


def read_series(zip_path, wanted):
    """Yield the parsed JSON series whose id satisfies wanted(series_id)."""
    with zipfile.ZipFile(zip_path) as z, z.open(z.namelist()[0]) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            m = SERIES_ID_RE.search(line[:300])
            if m and wanted(m.group(1)):
                yield json.loads(line)


def to_rows(series, period_col):
    df = pd.DataFrame(series["data"], columns=["period", "value"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    p = df["period"].astype(str)
    df[period_col] = (p.str[:4] + "-" + p.str[4:6]) if period_col == "month" else pd.to_datetime(p).dt.date
    df["series_id"] = series["series_id"]
    df["copyright"] = series.get("copyright")
    df["last_updated"] = series.get("last_updated")
    return df.drop(columns="period")


def area_type(area):
    if area == "U.S.":
        return "us_total"
    if "(PADD" in area:
        return "padd"
    if area.startswith("Federal Offshore"):
        return "federal_offshore"
    if area == "Alaska South":
        return "sub_state"
    return "state"


def main():
    ensure_dirs()
    for name, url in BULK.items():
        download(url, EIA_DIR / f"{name}.zip")

    # --- international: second production source for the 15 countries ------------------
    parts = []
    for s in read_series(EIA_DIR / "INTL.zip", lambda sid: sid in INTL_IDS):
        if s["units"] != "thousand barrels per day":
            raise SystemExit(f"unexpected units for {s['series_id']}: {s['units']}")
        df = to_rows(s, "month")
        df.insert(0, "country", INTL_IDS[s["series_id"]])
        df["series_name"] = s["name"]
        parts.append(df)
    intl = pd.concat(parts, ignore_index=True)
    missing = set(INTL_IDS.values()) - set(intl["country"])
    if missing:
        raise SystemExit(f"EIA INTL has no monthly crude series for: {sorted(missing)}")
    intl = intl[intl["month"] >= "2012-01"].rename(columns={"value": "eia_crude_production_kbd"})
    intl = intl.sort_values(["country", "month"]).reset_index(drop=True)
    intl.to_csv(PROCESSED / "eia_intl_crude_production.csv", index=False)
    print("EIA international crude production (thousand barrels/day):")
    print(intl.groupby("country").agg(first=("month", "min"), last=("month", "max"),
                                      months=("month", "size"),
                                      with_value=("eia_crude_production_kbd", lambda v: v.notna().sum()),
                                      copyright=("copyright", "first")).to_string())

    # --- PET: US areas and prices -------------------------------------------------------
    areas, prices_d, prices_m = [], [], []
    for s in read_series(EIA_DIR / "PET.zip",
                         lambda sid: sid.startswith("PET.MCRFP") or sid in PRICE_IDS):
        sid = s["series_id"]
        if sid in PRICE_IDS:
            df = to_rows(s, "date" if s["f"] == "D" else "month").rename(columns={"value": PRICE_IDS[sid]})
            (prices_d if s["f"] == "D" else prices_m).append(df)
            continue
        m = AREA_RE.match(s["name"])
        if not m or s["units"] != "Thousand Barrels per Day":
            continue
        df = to_rows(s, "month").rename(columns={"value": "eia_crude_production_kbd"})
        df.insert(0, "area", m.group("area"))
        df.insert(1, "area_type", area_type(m.group("area")))
        areas.append(df)

    us = pd.concat(areas, ignore_index=True)
    us = us[us["month"] >= "2012-01"].sort_values(["area_type", "area", "month"]).reset_index(drop=True)
    us.to_csv(PROCESSED / "eia_us_area_crude_production.csv", index=False)
    # consistency check: states + federal offshore should add up to the US total
    last = us["month"].max()
    parts_sum = us[us["area_type"].isin(["state", "federal_offshore"]) & (us["month"] == last)][
        "eia_crude_production_kbd"].sum()
    total = us.loc[(us["area"] == "U.S.") & (us["month"] == last), "eia_crude_production_kbd"].iloc[0]
    print(f"\nEIA US areas: {us['area'].nunique()} series, {us['month'].min()} .. {last}; "
          f"{last}: states + federal offshore = {parts_sum:,.0f} vs U.S. total {total:,.0f} kb/d")

    def merge_prices(frames, key):
        out = frames[0]
        for f in frames[1:]:
            out = out.merge(f, on=key, how="outer", suffixes=("", "_2"))
        keep = [key] + [c for c in ["brent_usd_bbl", "wti_usd_bbl"] if c in out]
        out = out[keep].sort_values(key)
        return out[pd.to_datetime(out[key].astype(str)) >= "2011-12-01"].reset_index(drop=True)

    daily = merge_prices([f[["date", c]] for f in prices_d for c in f.columns if c.endswith("_usd_bbl")], "date")
    monthly = merge_prices([f[["month", c]] for f in prices_m for c in f.columns if c.endswith("_usd_bbl")], "month")
    daily.to_csv(PROCESSED / "oil_prices_daily.csv", index=False)
    monthly.to_csv(PROCESSED / "oil_prices_monthly.csv", index=False)
    owners = sorted({f["copyright"].iloc[0] for f in prices_d + prices_m})
    print(f"prices: daily {daily['date'].min()} .. {daily['date'].max()}, monthly {monthly['month'].min()} .. "
          f"{monthly['month'].max()}; copyright field: {owners}")


if __name__ == "__main__":
    main()
