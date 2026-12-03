# Co-written by me and Claude Code (Anthropic), to place US flare sites in EIA areas; see the paper's appendix.
"""Stage 6: assign US flare sites to EIA production areas (states and federal offshore).

EIA reports US crude production by state plus two federal offshore areas,
"Federal Offshore--Gulf of America" and "Federal Offshore PADD 5" (Pacific).
State totals include production in that state's own waters. Each US flare site
is placed in one area, in this order:
  1. inside a state's land polygon (Census cartographic boundary file, which is
     clipped to the shoreline);
  2. offshore but within the state's waters - 3 nautical miles from shore, or
     9 nm for Texas and the Gulf coast of Florida (Submerged Lands Act) - that state;
  3. further out off a Gulf state - Federal Offshore--Gulf of America;
     off California - Federal Offshore PADD 5;
  4. off Alaska at any distance - Alaska (EIA has no separate Alaska offshore area);
  5. anything else is left unassigned and listed.
Distance to shore is measured to the nearest vertex of the 1:500,000 boundaries.

Output: data/processed/flare_sites_us_areas.csv
"""
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd
from matplotlib.path import Path as MplPath
from scipy.spatial import cKDTree

from helpers import PROCESSED, RAW, chord_to_km, download, to_unit_xyz

URL = "https://www2.census.gov/geo/tiger/GENZ2024/kml/cb_2024_us_state_500k.zip"
ZIP = RAW / "census" / "cb_2024_us_state_500k.zip"
KML_NS = {"k": "http://www.opengis.net/kml/2.2"}
NM_KM = 1.852
GULF_STATES = {"Texas", "Louisiana", "Mississippi", "Alabama", "Florida"}
NINE_NM_STATES = {"Texas", "Florida"}          # Florida: Gulf coast only (sites west of 81.5 W)
GULF_FEDERAL = "Federal Offshore--Gulf of America"
PACIFIC_FEDERAL = "Federal Offshore PADD 5"


def read_states():
    """[(state name, [ring as (n, 2) lon/lat array, ...]), ...] from the Census KML."""
    with zipfile.ZipFile(ZIP) as z:
        kml = [n for n in z.namelist() if n.endswith(".kml")][0]
        root = ET.fromstring(z.read(kml))
    states = []
    for pm in root.iter(f"{{{KML_NS['k']}}}Placemark"):
        name = pm.find(".//k:SimpleData[@name='NAME']", KML_NS).text
        rings = []
        for coords in pm.findall(".//k:outerBoundaryIs//k:coordinates", KML_NS):
            pts = [tuple(map(float, p.split(",")[:2])) for p in coords.text.split()]
            rings.append(np.array(pts))
        states.append((name, rings))
    return states


def main():
    download(URL, ZIP)
    sites = pd.read_csv(PROCESSED / "flare_sites.csv")
    us = sites[sites["iso3"] == "USA"].copy().reset_index(drop=True)
    pts = us[["longitude", "latitude"]].to_numpy()

    # 1. inside a land polygon
    area = np.full(len(us), None, dtype=object)
    for name, rings in read_states():
        for ring in rings:
            (x0, y0), (x1, y1) = ring.min(axis=0), ring.max(axis=0)
            cand = np.flatnonzero((area == None) & (pts[:, 0] >= x0) & (pts[:, 0] <= x1)  # noqa: E711
                                  & (pts[:, 1] >= y0) & (pts[:, 1] <= y1))
            if len(cand):
                inside = MplPath(ring).contains_points(pts[cand])
                area[cand[inside]] = name
    rule = np.where(area != None, "inside_state", None).astype(object)  # noqa: E711

    # distance from every site to the nearest boundary vertex, and that vertex's state
    verts, owner = [], []
    for name, rings in read_states():
        for ring in rings:
            verts.append(ring)
            owner += [name] * len(ring)
    verts = np.vstack(verts)
    tree = cKDTree(to_unit_xyz(verts[:, 1], verts[:, 0]))
    chord, idx = tree.query(to_unit_xyz(us["latitude"], us["longitude"]))
    shore_km = chord_to_km(chord)
    nearest = np.array(owner, dtype=object)[idx]

    # 2-4. offshore sites
    for i in np.flatnonzero(area == None):  # noqa: E711
        st, d, lon = nearest[i], shore_km[i], pts[i, 0]
        limit_nm = 9 if (st in NINE_NM_STATES and not (st == "Florida" and lon > -81.5)) else 3
        if d <= limit_nm * NM_KM:
            area[i], rule[i] = st, f"state_waters_{limit_nm}nm"
        elif st in GULF_STATES and pts[i, 1] < 31:
            area[i], rule[i] = GULF_FEDERAL, "federal_offshore"
        elif st == "California":
            area[i], rule[i] = PACIFIC_FEDERAL, "federal_offshore"
        elif st == "Alaska":
            area[i], rule[i] = "Alaska", "alaska_offshore"
        else:
            rule[i] = "unassigned"

    us["us_area"] = area
    us["us_area_rule"] = rule
    us["shore_dist_km"] = np.where(rule == "inside_state", 0.0, shore_km.round(2))
    us["nearest_state"] = nearest
    cols = ["site_id", "latitude", "longitude", "segment", "type", "oil_upstream",
            "us_area", "us_area_rule", "shore_dist_km", "nearest_state"]
    us[cols].to_csv(PROCESSED / "flare_sites_us_areas.csv", index=False)

    print(f"{len(us):,} US flare sites; rules: {us['us_area_rule'].value_counts().to_dict()}")
    oil = us[us["oil_upstream"]]
    print(f"oil-upstream sites per EIA area ({len(oil):,} sites):")
    print(oil["us_area"].fillna("(unassigned)").value_counts().to_string())
    left = us[us["us_area_rule"] == "unassigned"]
    if len(left):
        print("unassigned sites:")
        print(left[["site_id", "latitude", "longitude", "type", "nearest_state", "shore_dist_km"]].to_string(index=False))


if __name__ == "__main__":
    main()
