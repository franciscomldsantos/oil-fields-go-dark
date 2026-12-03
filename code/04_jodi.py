# Co-written by me and Claude Code (Anthropic), to download and clean the JODI data; see the paper's appendix.
"""Stage 4: JODI-Oil World Database monthly crude oil production.

Output: data/processed/jodi_crude_production.csv - one row per country, month and
unit for ENERGY_PRODUCT = CRUDEOIL, FLOW_BREAKDOWN = INDPROD (production).
Non-numeric JODI symbols are kept in obs_symbol and the value is left empty.
"""
import pandas as pd

from helpers import COUNTRIES, PROCESSED, RAW, download, ensure_dirs

JODI_BASE = "https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/"
JODI_DIR = RAW / "jodi"
YEARS = range(2012, 2027)

# from https://www.jodidata.org/oil/support/user-guide/assessments.aspx
ASSESSMENT = {
    "1": "blue: reasonable levels of comparability",
    "2": "yellow: consult metadata / use with caution",
    "3": "white: data has not been assessed",
    "4": "purple: data under verification",
}
SYMBOLS = {
    "-": "data not reported",
    "..": "conversion factor not available",
    "x": "unit not applicable",
    "N/A": "data not applicable",
}


def jodi_url(year):
    # the current-year file has a different name on the download page
    return JODI_BASE + (f"primaryyear{year}.csv" if year == 2026 else f"{year}.csv")


def main():
    ensure_dirs()
    frames = []
    for y in YEARS:
        path = download(jodi_url(y), JODI_DIR / f"primary_{y}.csv")
        frames.append(pd.read_csv(path, dtype=str, keep_default_na=False))
    df = pd.concat(frames, ignore_index=True)

    iso2_to_name = {v["iso2"]: k for k, v in COUNTRIES.items()}
    crude = df[df["REF_AREA"].isin(iso2_to_name)
               & df["ENERGY_PRODUCT"].eq("CRUDEOIL")
               & df["FLOW_BREAKDOWN"].eq("INDPROD")].copy()
    if crude.duplicated(["REF_AREA", "TIME_PERIOD", "UNIT_MEASURE"]).any():
        raise SystemExit("Duplicate JODI rows for a country/month/unit - check the files.")

    value = pd.to_numeric(crude["OBS_VALUE"], errors="coerce")
    out = pd.DataFrame({
        "country": crude["REF_AREA"].map(iso2_to_name),
        "iso2": crude["REF_AREA"],
        "month": crude["TIME_PERIOD"],
        "unit": crude["UNIT_MEASURE"],
        "value": value,
        "obs_symbol": crude["OBS_VALUE"].where(value.isna(), ""),
        "assessment_code": crude["ASSESSMENT_CODE"],
    })
    unknown = set(out["obs_symbol"]) - set(SYMBOLS) - {""}
    if unknown:
        raise SystemExit(f"Unknown JODI symbols: {unknown}")
    out["obs_symbol_meaning"] = out["obs_symbol"].map(SYMBOLS).fillna("")
    out["assessment_meaning"] = out["assessment_code"].map(ASSESSMENT)
    out = out.sort_values(["country", "month", "unit"]).reset_index(drop=True)
    out.to_csv(PROCESSED / "jodi_crude_production.csv", index=False)

    kbd = out[out["unit"] == "KBD"]
    print(f"rows: {len(out):,}; months {kbd['month'].min()} .. {kbd['month'].max()}")
    print(kbd.assign(reported=kbd["value"].notna())
          .groupby("country")["reported"].agg(["size", "sum"]).rename(columns={"size": "months", "sum": "with_value"})
          .to_string())


if __name__ == "__main__":
    main()
