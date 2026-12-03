# Co-written by me and Claude Code (Anthropic), to build the flare-site list; see the paper's appendix.
"""Stage 1: flare site locations from the EOG annual global gas flare files (2012-2024).

Output: data/processed/flare_sites.csv - one row per physical flare site with
country, latitude, longitude, segment/type and the years in which EOG lists it.
"""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from helpers import COUNTRIES, PROCESSED, RAW, download, ensure_dirs, km_to_chord, to_unit_xyz

EOG_BASE = "https://eogdata.mines.edu/global_flare_data/"
EOG_FILES = {
    "2012-2016": "VIIRS_Global_flaring_d.7_slope_0.0298_2012-2016_web.xlsx",
    "2017": "VIIRS_Global_flaring_d.7_slope_0.029353_2017_web_v1.xlsx",
    "2018": "VIIRS_Global_flaring_d.7_slope_0.029353_2018_web.xlsx",
    "2019": "VIIRS_Global_flaring_d.7_slope_0.029353_2019_web_v20201114.xlsx",
    "2020": "VIIRS_Global_flaring_d.7_slope_0.029353_2020_web_v1.xlsx",
    "2021": "VIIRS_Global_flaring_d.7_slope_0.029353_2021_web.xlsx",
    "2022": "VIIRS_Global_flaring_d.7_slope_0.029353_2022_v20230526_web.xlsx",
    "2023": "VIIRS_Global_flaring_d.7_slope_0.029353_2023_v20230614_web_IDmatch.xlsx",
    "2024": "VIIRS_Global_flaring_d.7_slope_0.029353_2024_v20240730_web_IDmatch.xlsx",
}
EOG_DIR = RAW / "eog_flares"

# Points from different years closer than this are treated as the same site.
# Chosen from the data: within one year, <1.5% of sites have a neighbour closer
# than 0.5 km, while most year-to-year matches are <0.2 km (see docs/data_notes.md).
MATCH_KM = 0.5

# EOG ISO labels that are not plain ISO3 codes
ISO_FIX = {"KWTCROP": "KWT", "SAUCROP": "SAU"}
NEUTRAL_ZONE = "SAUKWTNZ"

# EOG 'Type' values -> (segment, type)
TYPE_MAP = {
    "flare": ("upstream", "upstream_oil"),        # 2017 upstream sheet ('gas' listed separately)
    "upstream oil": ("upstream", "upstream_oil"),
    "upstream gas": ("upstream", "upstream_gas"),
    "gas": ("upstream", "upstream_gas"),          # 'gas field upstream' (2019 definition sheet)
    "upstream": ("upstream", None),               # oil in 2018-2019; oil+gas unsplit in 2012-16 and 2024 (set below)
    "refinery": ("downstream_oil", "refinery"),
    "opp": ("downstream_oil", "oil_processing_plant"),
    "lng": ("downstream_gas", "lng_terminal"),
    "gpp": ("downstream_gas", "gas_processing_plant"),
    "gas downstream": ("downstream_gas", "gas_downstream_unsplit"),  # 2012-2016 only
    "midstream": ("midstream", "midstream"),
}
# labels that do not say which sub-type a site is; a specific label from another year wins
UNSPLIT_TYPES = {"upstream_unsplit", "gas_downstream_unsplit"}


def _norm_cols(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_").replace(".", "").replace(",", "") for c in df.columns]
    return df


def _site_sheets(xl):
    """Sheets holding one row per flare (skip country summaries, the 2019
    'all flares' duplicate of upstream+downstream, and the definitions sheet)."""
    return [s for s in xl.sheet_names
            if s.lower().startswith("flare") and "definition" not in s.lower()]


def read_points():
    """All site-year points: one row per (catalogue row, year it is active)."""
    out = []
    for label, fname in EOG_FILES.items():
        xl = pd.ExcelFile(EOG_DIR / fname)
        for sheet in _site_sheets(xl):
            df = _norm_cols(pd.read_excel(xl, sheet_name=sheet))
            # 18 rows in 2018-2019 have no country/ISO; they stay missing (not guessed)
            base = pd.DataFrame({
                "eog_country": df["country"].str.strip(),
                "eog_iso": df["iso_code"].str.strip(),
                "latitude": df["latitude"].astype(float),
                "longitude": df["longitude"].astype(float),
                "eog_type": df["type"].astype(str).str.strip().str.lower(),
                "sheet": sheet,
                "source_file": fname,
            })
            if label == "2012-2016":
                # one catalogue for five years; a site is active in a year if
                # EOG detected it at all that year
                for y in range(2012, 2017):
                    active = (df[f"detection_frequency_{y}"] > 0) | (df[f"bcm_{y}"] > 0)
                    out.append(base[active.values].assign(year=y))
            else:
                out.append(base.assign(year=int(label)))
    pts = pd.concat(out, ignore_index=True)

    seg_type = pts["eog_type"].map(TYPE_MAP)
    unknown = sorted(pts.loc[seg_type.isna(), "eog_type"].unique())
    if unknown:
        raise SystemExit(f"Unmapped EOG flare types: {unknown}")
    pts["segment"] = seg_type.str[0]
    pts["type"] = seg_type.str[1]
    plain_up = pts["eog_type"].eq("upstream")
    pts.loc[plain_up & pts["year"].isin([2018, 2019]), "type"] = "upstream_oil"
    pts.loc[plain_up & ~pts["year"].isin([2018, 2019]), "type"] = "upstream_unsplit"

    pts["iso3"] = pts["eog_iso"].replace(ISO_FIX)
    return pts


def build_sites(pts):
    """Link site-year points into sites, year by year.

    Each new year's points are matched to the nearest existing site within
    MATCH_KM, one-to-one (an existing site absorbs at most one point per year),
    so two distinct flares appearing in the same year are never merged.
    Unmatched points start new sites. A site keeps the coordinates of its first
    appearance.
    """
    site_xyz = np.empty((0, 3))
    site_of_point = np.full(len(pts), -1)
    max_chord = km_to_chord(MATCH_KM)
    n_sites = 0

    for year in sorted(pts["year"].unique()):
        idx = np.flatnonzero(pts["year"].values == year)
        xyz = to_unit_xyz(pts["latitude"].values[idx], pts["longitude"].values[idx])
        assigned = np.full(len(idx), -1)
        if n_sites:
            tree = cKDTree(site_xyz)
            dist, nn = tree.query(xyz, distance_upper_bound=max_chord)
            used = set()
            for i in np.argsort(dist):
                if np.isinf(dist[i]):
                    break
                if nn[i] not in used:
                    assigned[i] = nn[i]
                    used.add(nn[i])
        new = assigned < 0
        assigned[new] = np.arange(n_sites, n_sites + new.sum())
        n_sites += new.sum()
        site_xyz = np.vstack([site_xyz, xyz[new]])
        site_of_point[idx] = assigned

    pts = pts.assign(site=site_of_point)
    return pts


def _mode_latest(s, years):
    """Most frequent non-missing value; ties go to the value seen in the latest year."""
    s, years = s[s.notna()], years[s.notna()]
    if s.empty:
        return np.nan
    counts = s.value_counts()
    top = counts[counts == counts.max()].index
    if len(top) == 1:
        return top[0]
    return s[s.isin(top)].iloc[np.argmax(years[s.isin(top)].values)]


def summarise_sites(pts):
    pts = pts.sort_values(["site", "year"])
    rows = []
    for site, g in pts.groupby("site", sort=True):
        first = g.iloc[0]
        iso = _mode_latest(g["iso3"], g["year"])
        seg = _mode_latest(g["segment"], g["year"])
        in_seg = g[g["segment"] == seg]
        specific = in_seg[~in_seg["type"].isin(UNSPLIT_TYPES)]
        typ = _mode_latest((specific if len(specific) else in_seg)["type"],
                           (specific if len(specific) else in_seg)["year"])
        years = sorted(g["year"].unique())
        rows.append({
            "iso3": iso,
            "latitude": round(first["latitude"], 6),
            "longitude": round(first["longitude"], 6),
            "segment": seg,
            "type": typ,
            "years": ";".join(map(str, years)),
            "first_year": years[0],
            "last_year": years[-1],
            "n_years": len(years),
            "eog_iso_labels": ";".join(sorted(g["eog_iso"].fillna("<blank>").unique())),
            "eog_country_labels": ";".join(sorted(g["eog_country"].fillna("<blank>").unique())),
        })
    sites = pd.DataFrame(rows)

    iso_to_name = {v["iso3"]: k for k, v in COUNTRIES.items()}
    iso_to_name[NEUTRAL_ZONE] = "Saudi-Kuwaiti Neutral Zone"
    eog_names = pts.dropna(subset=["iso3"]).drop_duplicates("iso3").set_index("iso3")["eog_country"]
    sites["country"] = sites["iso3"].map(iso_to_name).fillna(sites["iso3"].map(eog_names))
    sites["in_study"] = sites["iso3"].isin(iso_to_name.keys()) & (sites["iso3"] != NEUTRAL_ZONE)
    # the sites used for the monthly oil totals: upstream, not classed as gas fields
    sites["oil_upstream"] = sites["segment"].eq("upstream") & ~sites["type"].eq("upstream_gas")
    sites = sites.sort_values(["country", "latitude", "longitude"]).reset_index(drop=True)
    sites.insert(0, "site_id", [f"S{i:06d}" for i in range(1, len(sites) + 1)])
    cols = ["site_id", "country", "iso3", "latitude", "longitude", "segment", "type",
            "oil_upstream", "in_study", "years", "first_year", "last_year", "n_years",
            "eog_iso_labels", "eog_country_labels"]
    return sites[cols]


def main():
    ensure_dirs()
    for fname in EOG_FILES.values():
        download(EOG_BASE + fname, EOG_DIR / fname)

    pts = read_points()
    pts = build_sites(pts)
    sites = summarise_sites(pts)
    sites.to_csv(PROCESSED / "flare_sites.csv", index=False)

    # diagnostics printed for docs/data_notes.md
    print(f"site-year points: {len(pts):,}  ->  sites: {len(sites):,}")
    name_iso_mismatch = pts.groupby("site")["iso3"].nunique().gt(1).sum()
    print(f"sites whose EOG ISO label changes across years: {name_iso_mismatch}")
    print(f"sites with no country label in any year: {sites['iso3'].isna().sum()}")
    named = pts["eog_country"].notna() & pts["iso3"].notna()
    print("name/ISO disagreements (site-year rows):")
    print(pts[named & pts["iso3"].isin([v['iso3'] for v in COUNTRIES.values()])]
          .groupby(["eog_country", "iso3"]).size().to_string())
    study = sites[sites["in_study"]]
    summary = (study.groupby("country")
               .agg(sites_all=("site_id", "size"),
                    upstream_oil_sites=("oil_upstream", "sum"),
                    upstream_gas_sites=("type", lambda t: (t == "upstream_gas").sum()),
                    downstream_midstream=("segment", lambda s: (s != "upstream").sum()))
               .sort_values("sites_all", ascending=False))
    print(summary.to_string())
    print("Neutral Zone sites:", (sites["iso3"] == NEUTRAL_ZONE).sum())
    summary.to_csv(PROCESSED / "flare_sites_by_country.csv")


if __name__ == "__main__":
    main()
