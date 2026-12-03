# Co-written by me and Claude Code (Anthropic), to share code between stages; see the paper's appendix.
"""Shared code for 'Did the oil fields go dark?': the data pipeline (stages 01-08)
and the analysis notebooks (09-13).

All paths are relative to the project root (the parent of code/), so scripts and
notebooks work no matter which directory they are launched from.
"""
import csv
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
MANIFEST = DOCS / "download_manifest.csv"

FIRMS_PROCESSED = PROCESSED / "firms"     # split detection files (stage 3)

# Last month of each production source in the files used for the paper (retrieved 2 and 7 November 2026,
# docs/sources.md). JODI and EIA publish new months every month; a later download would otherwise add months
# and change the test set. Earlier months can still be revised by the providers (see download()).
LAST_MONTH = {"jodi": "2026-08", "eia_intl": "2026-06", "eia_us": "2026-08"}

FLARE_RADIUS_KM = 2.0
EARTH_RADIUS_KM = 6371.0088

# FIRMS products per sensor: (standard processing, near-real-time). The two sensors
# are separate series and are never added or averaged (that would double-count flares).
SENSORS = {
    "snpp": ("VIIRS_SNPP_SP", "VIIRS_SNPP_NRT"),       # Suomi-NPP, main series
    "n20": ("VIIRS_NOAA20_SP", "VIIRS_NOAA20_NRT"),    # NOAA-20, check series (from 2018-04)
}
SENSOR_NAMES = {"snpp": "Suomi-NPP", "n20": "NOAA-20"}


def sensor_of(source):
    """'VIIRS_NOAA20_NRT' -> 'n20'."""
    return next(s for s, products in SENSORS.items() if source in products)

# name used in outputs -> codes used by each source
COUNTRIES = {
    "Algeria":              {"iso3": "DZA", "iso2": "DZ"},
    "Angola":               {"iso3": "AGO", "iso2": "AO"},
    "Iran":                 {"iso3": "IRN", "iso2": "IR"},
    "Iraq":                 {"iso3": "IRQ", "iso2": "IQ"},
    "Kazakhstan":           {"iso3": "KAZ", "iso2": "KZ"},
    "Kuwait":               {"iso3": "KWT", "iso2": "KW"},
    "Libya":                {"iso3": "LBY", "iso2": "LY"},
    "Mexico":               {"iso3": "MEX", "iso2": "MX"},
    "Nigeria":              {"iso3": "NGA", "iso2": "NG"},
    "Oman":                 {"iso3": "OMN", "iso2": "OM"},
    "Russia":               {"iso3": "RUS", "iso2": "RU"},
    "Saudi Arabia":         {"iso3": "SAU", "iso2": "SA"},
    "United Arab Emirates": {"iso3": "ARE", "iso2": "AE"},
    "United States":        {"iso3": "USA", "iso2": "US"},
    "Venezuela":            {"iso3": "VEN", "iso2": "VE"},
}

USER_AGENT = "Mozilla/5.0 (HEC Lausanne student project; data collection)"

# FIRMS download boxes: west, south, east, north. Each contains all study-country
# flare sites of the listed countries plus a margin of >= 0.05 deg (~5 km). Two
# refinery sites are deliberately left out (Kaduna, Nigeria; Hawaii, US).
# See docs/data_notes.md.
FIRMS_BOXES = {
    "IRQ":         ((40.90, 30.00, 48.20, 37.25), "Iraq (proof run; also inside MENA)"),
    "MENA":        ((-0.60, 16.80, 61.00, 38.45), "Algeria, Libya, Iraq, Kuwait, Saudi Arabia, Neutral Zone, Iran, UAE, Oman"),
    "RUS_KAZ":     ((20.20, 42.20, 177.00, 72.40), "Russia, Kazakhstan"),
    "AMERICAS":    ((-125.00, 7.00, -61.40, 49.50), "United States (Lower 48, Gulf, PR/USVI), Mexico, Venezuela"),
    "ALASKA":      ((-158.20, 59.50, -146.00, 70.60), "United States (Alaska)"),
    "GULF_GUINEA": ((2.80, -8.90, 13.60, 7.60), "Nigeria, Angola"),
}


def ensure_dirs():
    for d in (RAW, PROCESSED, DOCS):
        d.mkdir(parents=True, exist_ok=True)


def get_firms_key():
    """Read FIRMS_MAP_KEY from .env. Never print or log the returned value."""
    from dotenv import dotenv_values
    key = (dotenv_values(ROOT / ".env").get("FIRMS_MAP_KEY") or "").strip()
    if not key:
        raise SystemExit("FIRMS_MAP_KEY is empty in .env - add your key there first.")
    return key


def _log_download(url, path, nbytes, sha256):
    new = not MANIFEST.exists()
    with open(MANIFEST, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["retrieved_utc", "url", "local_path", "bytes", "sha256"])
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), url,
                    path.relative_to(ROOT).as_posix(), nbytes, sha256])


def _earlier_hashes(url):
    """SHA-256 hashes of earlier downloads of url, from the manifest kept in git."""
    if not MANIFEST.exists():
        return set()
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        return {row["sha256"] for row in csv.DictReader(f) if row["url"] == url}


def download(url, dest, overwrite=False, retries=3, timeout=300):
    """Download url to dest (skip if it already exists) and record it in the manifest.

    Providers revise their files (JODI and EIA every month), so a new download is
    compared with the copies recorded in docs/download_manifest.csv, and a note is
    printed when it differs from all of them.
    """
    dest = Path(dest)
    if dest.exists() and not overwrite:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
            r.raise_for_status()
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(r.content)
            tmp.replace(dest)
            sha = hashlib.sha256(r.content).hexdigest()
            earlier = _earlier_hashes(url)
            if earlier and sha not in earlier:
                print(f"note: {dest.name} differs from the copy used for the paper "
                      "(docs/download_manifest.csv): the provider has updated it, so results may differ slightly")
            _log_download(url, dest, len(r.content), sha)
            return dest
        except requests.RequestException as e:
            last_err = e
            time.sleep(5 * attempt)
    raise RuntimeError(f"Download failed after {retries} attempts: {url} ({last_err})")


def to_unit_xyz(lat, lon):
    """Lat/lon in degrees -> 3D unit vectors, so chord distance can be used with a KD-tree."""
    lat, lon = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


def km_to_chord(km):
    return 2 * np.sin(km / (2 * EARTH_RADIUS_KM))


def chord_to_km(chord):
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.clip(chord / 2, 0, 1))


# ---------------------------------------------------------------------------
# Analysis (notebooks 09-13)
# ---------------------------------------------------------------------------
RESULTS = ROOT / "results"            # small result tables saved by the notebooks
FIGURES = ROOT / "figures"            # figures for the paper (13_figures_tables.ipynb)
TABLES = ROOT / "paper" / "tables"    # LaTeX tables for the paper (13_figures_tables.ipynb)

SEED = 2026
TRAIN_LAST = "2024-12"    # models are fitted on months up to here (2012-2024)
TEST_FIRST = "2025-01"    # 2025-2026 is the test set, used once for the final evaluation
MIN_NIGHTS = 10           # a sensor-month is used only with at least this many observed nights
MAX_GAP = 3               # a change may span at most this many months (gaps in the target)
TARGETS = {"jodi": "jodi_crude_kbd", "eia": "eia_crude_kbd"}
LEVELS = ["log_frp", "log_det", "log_sites", "night_share"]      # heat signals in levels
SIGNALS = ["d_log_frp", "d_log_det", "d_log_sites", "d_night_share"]   # their changes: model inputs
SIGNAL_LABELS = {"d_log_frp": "change in log FRP per night",
                 "d_log_det": "change in log detections per night",
                 "d_log_sites": "change in log active sites",
                 "d_night_share": "change in share of nights with a detection"}


def load_panel():
    """The monthly country panel written by 07_build_monthly.py."""
    return pd.read_csv(PROCESSED / "flares_monthly.csv")


def heat_levels(panel, sensor="snpp"):
    """The four heat signals for one sensor, one row per country-month.

    log_frp      log(1 + FRP per observed night, MW): how much heat
    log_det      log(1 + detections per observed night): how many hot pixels
    log_sites    log(1 + flare sites seen burning in the month): how widespread
    night_share  share of observed nights with at least one detection: how regular
    log(1 + x) keeps a month with no detected heat defined. Months with fewer than
    MIN_NIGHTS observed nights are left empty: too few nights to measure the month.
    """
    nights = panel[f"{sensor}_nights_observed"]
    out = pd.DataFrame({
        "country": panel["country"],
        "month": panel["month"],
        "nights": nights,
        "log_frp": np.log1p(panel[f"{sensor}_frp_per_night_mw"]),
        "log_det": np.log1p(panel[f"{sensor}_detections"].astype(float) / nights),
        "log_sites": np.log1p(panel[f"{sensor}_active_sites"].astype(float)),
        "night_share": panel[f"{sensor}_nights_with_detection"].astype(float) / nights,
    })
    out.loc[nights < MIN_NIGHTS, LEVELS] = np.nan
    return out


def seasonal_profile(levels):
    """Each country's average calendar-month pattern in the heat signals.

    For every country and calendar month: the mean deviation of each signal from
    the country's own mean, over the training months only (up to TRAIN_LAST), so
    nothing from the test years is used. Heat has a strong calendar cycle (cloud
    seasons, winter, short summer nights) that crude output does not share.
    """
    train = levels[levels["month"] <= TRAIN_LAST].dropna(subset=LEVELS)
    deviation = train[LEVELS] - train.groupby("country")[LEVELS].transform("mean")
    return deviation.groupby([train["country"], train["month"].str[5:]]).mean()


def deseasonalise(levels, profile):
    """Subtract each country's calendar-month pattern (from seasonal_profile) from the signals."""
    key = pd.MultiIndex.from_arrays([levels["country"], levels["month"].str[5:]])
    out = levels.copy()
    out[LEVELS] = levels[LEVELS].to_numpy() - profile.reindex(key).to_numpy()
    return out


def changes(panel, sensor="snpp", target="jodi", seasonal=True):
    """One row per country and month t with a reported target value.

    dy is the change in log output since the last reported month s (the naive
    baseline predicts dy = 0, i.e. output stays at its last reported value); the
    d_* columns are the changes in the heat signals over the same months, after
    removing each country's calendar pattern (unless seasonal=False). Rows are
    dropped when s is more than MAX_GAP months before t, or when heat is missing
    in s or t. Nothing is filled in.
    """
    df = heat_levels(panel, sensor)
    if seasonal:
        df = deseasonalise(df, seasonal_profile(df))
    df["y"] = panel[TARGETS[target]]
    df = df[df["y"] > 0].sort_values(["country", "month"]).copy()   # months with a reported value
    df["ordinal"] = pd.PeriodIndex(df["month"], freq="M").asi8
    prev = df.groupby("country").shift(1)                            # the last reported month
    out = pd.DataFrame({
        "country": df["country"], "month": df["month"], "prev_month": prev["month"],
        "gap": df["ordinal"] - prev["ordinal"],
        "y": df["y"], "y_prev": prev["y"],
        "dy": np.log(df["y"]) - np.log(prev["y"]),
        "nights": df["nights"], "nights_prev": prev["nights"],
    })
    for s in LEVELS:
        out[f"d_{s}"] = df[s] - prev[s]
    out = out.dropna(subset=["dy"] + SIGNALS)
    out = out[out["gap"] <= MAX_GAP].copy()
    out["gap"] = out["gap"].astype(int)
    out["year"] = out["month"].str[:4].astype(int)
    out["test"] = out["month"] >= TEST_FIRST
    return out.reset_index(drop=True)


def errors(actual, predicted):
    """MAE and RMSE of predicted changes in log output, in percent (100 x log points)."""
    e = 100 * (np.asarray(actual, float) - np.asarray(predicted, float))
    return {"n": len(e), "mae_pct": float(np.mean(np.abs(e))), "rmse_pct": float(np.sqrt(np.mean(e ** 2)))}


CHANGE_FORMULAS = {   # the 2 x 2 design of notebook 09; the naive forecast (no change) needs no fit
    "heat only": "dy ~ 0 + " + " + ".join(SIGNALS),
    "drift": "dy ~ 0 + C(country)",
    "drift + heat": "dy ~ 0 + C(country) + " + " + ".join(SIGNALS),
}


def fit_change_models(train):
    """Fit the three regressions of CHANGE_FORMULAS, with standard errors clustered by country."""
    import statsmodels.formula.api as smf
    groups = pd.factorize(train["country"])[0]
    return {name: smf.ols(f, data=train).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
            for name, f in CHANGE_FORMULAS.items()}


def predict_changes(test, fits):
    """Predicted changes in log output for the test months: naive (0) and each fitted model."""
    pred = test.copy()
    pred["naive"] = 0.0
    for name, fit in fits.items():
        pred[name] = fit.predict(test)
    return pred


def forecast_table(pred, models):
    """Errors (in percent) of each model's predicted changes, and the test of its gain over the naive forecast."""
    rows = {}
    for m in models:
        rows[m] = errors(pred["dy"], pred[m])
        if m != "naive":
            gain = loss_gain(pred["dy"], pred[m], pred["country"])
            rows[m] |= {"gain_vs_naive": gain["mean_loss_gain"], "gain_p": gain["p"]}
    return pd.DataFrame(rows).T


def loss_gain(actual, predicted, groups):
    """Does a model beat the naive baseline (predicted change 0) by more than chance?

    For each test month the loss difference d = (naive error)^2 - (model error)^2, in
    squared percentage points; its mean is tested against zero with standard errors
    clustered by country (a panel version of the Diebold-Mariano comparison).
    Positive = the model beats the naive baseline.
    """
    import statsmodels.formula.api as smf
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    df = pd.DataFrame({"d": 1e4 * (actual ** 2 - (actual - predicted) ** 2)})
    fit = smf.ols("d ~ 1", data=df).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(groups)[0]},
                                        use_t=True)
    return {"mean_loss_gain": float(fit.params["Intercept"]), "se": float(fit.bse["Intercept"]),
            "p": float(fit.pvalues["Intercept"])}


def year_folds(train, first_val_year=2018):
    """Expanding-window validation inside the training years: fit on all years
    before v, validate on year v, for v = first_val_year .. last training year."""
    years = train["year"].to_numpy()
    for v in range(first_val_year, years.max() + 1):
        yield v, np.flatnonzero(years < v), np.flatnonzero(years == v)


# Chart style: categorical colours in a fixed order (validated reference palette,
# light mode), hairline grid, thin lines, secondary ink for axes. One y-axis per chart.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def set_style():
    import matplotlib.pyplot as plt
    from cycler import cycler
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight",
        "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5, "legend.fontsize": 8,
        "axes.prop_cycle": cycler(color=PALETTE),
        "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK_2,
        "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "grid.linestyle": "-",
        "xtick.color": INK_2, "ytick.color": INK_2, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "lines.linewidth": 1.4, "lines.markersize": 4, "legend.frameon": False,
    })


def latex_table(df, name, caption, label, index=False):
    """Write df as a booktabs LaTeX table to paper/tables/<name>.tex (values as already formatted)."""
    df = df.reset_index() if index else df
    esc = lambda v: str(v).replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")
    caption = caption.replace("%", r"\%")     # % starts a comment in LaTeX
    # adjustbox shrinks a table only if it is wider than the text block (package adjustbox, see paper/main.tex)
    lines = [r"\begin{table}[htbp]", r"\centering", r"\small",
             rf"\caption{{{caption}}}", rf"\label{{{label}}}",
             r"\begin{adjustbox}{max width=\linewidth}",
             r"\begin{tabular}{l" + "r" * (df.shape[1] - 1) + "}", r"\toprule",
             " & ".join(esc(c) for c in df.columns) + r" \\", r"\midrule"]
    lines += [" & ".join("" if pd.isna(v) else esc(v) for v in row) + r" \\" for row in df.itertuples(index=False)]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table}"]
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
