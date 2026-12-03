# Co-written by me and Claude Code (Anthropic), to download the satellite detections; see the paper's appendix.
"""Stage 2: download NASA FIRMS VIIRS detections, Suomi-NPP and (as a separate series) NOAA-20,
standard processing then near-real-time.

The FIRMS 'country' endpoint is currently disabled (it answers 'Invalid API call.'),
so detections are requested with the 'area' endpoint over bounding boxes that
contain every study-country flare site. Each request covers at most 5 days (the
documented DAY_RANGE limit) and costs ~2 transactions per day, whatever the box
size, so a few large boxes are much cheaper than many small ones.

Raw output, one gzip CSV per box / source / year, exactly as returned by FIRMS:
    data/raw/firms/<BOX>/<SOURCE>_<YEAR>.csv.gz
A year file is written only after all of its requests succeeded, so re-running
the script resumes from the first missing year.

Usage:
    python code/02_firms_download.py --boxes IRQ      # proof run
    python code/02_firms_download.py                  # all boxes (IRQ first), Suomi-NPP
    python code/02_firms_download.py --sensor noaa20  # NOAA-20 as a separate series (no IRQ box)
    python code/02_firms_download.py --plan           # show plan, no data requests
"""
import argparse
import csv
import gzip
import io
import json
import re
import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from helpers import FIRMS_BOXES, PROCESSED, RAW, ensure_dirs, get_firms_key

API = "https://firms.modaps.eosdis.nasa.gov"
# (standard processing, near-real-time) per satellite. Each satellite is its own
# series and is never added to another (that would double-count flares).
SENSORS = {
    "snpp": ("VIIRS_SNPP_SP", "VIIRS_SNPP_NRT"),
    "noaa20": ("VIIRS_NOAA20_SP", "VIIRS_NOAA20_NRT"),
}
MISSING_LABEL = {"snpp": "NPP", "noaa20": "NOAA-20"}
MAX_DAYS = 5                                     # DAY_RANGE 1..5 per current API docs
MIN_SECONDS_BETWEEN = 1.5                        # 5-day call = 10 tx -> <=4,000 tx / 10 min
TX_SOFT_LIMIT = 4000                             # pause if the key gets close to 5,000 / 10 min
FIRMS_DIR = RAW / "firms"
LOG = FIRMS_DIR / "request_log.csv"

BOXES = FIRMS_BOXES


class Firms:
    def __init__(self, key):
        self.key = key
        self.session = requests.Session()
        self.last_call = 0.0
        self.calls_since_status = 0

    def _get(self, path, timeout=600):
        wait = MIN_SECONDS_BETWEEN - (time.time() - self.last_call)
        if wait > 0:
            time.sleep(wait)
        self.last_call = time.time()
        return self.session.get(API + path, timeout=timeout)

    def _redact(self, text):
        return text.replace(self.key, "[MAP_KEY]")

    def status(self):
        r = self._get(f"/mapserver/mapkey_status/?MAP_KEY={self.key}", timeout=60)
        return json.loads(r.text)

    def throttle(self):
        """Every 50 calls, check the key's transaction count and wait if close to the limit."""
        self.calls_since_status += 1
        if self.calls_since_status < 50:
            return
        self.calls_since_status = 0
        try:
            tx = self.status()["current_transactions"]
        except Exception:
            return
        while tx > TX_SOFT_LIMIT:
            print(f"    {tx} transactions in the current window - waiting 60 s", flush=True)
            time.sleep(60)
            tx = self.status()["current_transactions"]

    def availability(self):
        r = self._get(f"/api/data_availability/csv/{self.key}/ALL", timeout=120)
        r.raise_for_status()
        return r.text

    def area(self, source, box, start, days, retries=8):
        """One area request; returns the CSV text ('' = FIRMS returned an empty body)."""
        bbox = ",".join(f"{v:g}" for v in box)
        path = f"/api/area/csv/{self.key}/{source}/{bbox}/{days}/{start.isoformat()}"
        for attempt in range(1, retries + 1):
            try:
                self.throttle()
                r = self._get(path)
                text = r.text
                if r.status_code == 200 and (text == "" or text.startswith("latitude,")):
                    return text
                msg = self._redact(text[:200]).strip()
                if "limit" in msg.lower():
                    print(f"    transaction limit message, waiting 10 min: {msg}", flush=True)
                    time.sleep(600)
                    continue
                print(f"    HTTP {r.status_code} attempt {attempt}: {msg}", flush=True)
            except requests.RequestException as e:
                print(f"    {type(e).__name__} attempt {attempt}: {self._redact(str(e))[:200]}", flush=True)
            time.sleep(min(30 * attempt, 300))
        raise RuntimeError(f"FIRMS request kept failing: {source} {bbox} {start} +{days}d")


def parse_availability(text, sources):
    df = pd.read_csv(io.StringIO(text))
    df = df.set_index("data_id")
    return {s: (date.fromisoformat(df.loc[s, "min_date"]), date.fromisoformat(df.loc[s, "max_date"]))
            for s in sources}


def plan_ranges(avail, today, sp, nrt):
    """(source, first_day, last_day) - SP for its whole range, NRT only after SP ends."""
    sp0, sp1 = avail[sp]
    nrt0, nrt1 = avail[nrt]
    out = [(sp, sp0, sp1)]
    nrt_start = max(nrt0, sp1 + timedelta(days=1))
    if nrt_start <= min(nrt1, today):
        out.append((nrt, nrt_start, min(nrt1, today)))
    return out


def year_chunks(year, first, last):
    """5-day chunks inside one calendar year (the last one may be shorter)."""
    d = max(first, date(year, 1, 1))
    end = min(last, date(year, 12, 31))
    while d <= end:
        n = min(MAX_DAYS, (end - d).days + 1)
        yield d, n
        d += timedelta(days=n)


def log_request(row):
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def download_box_year(firms, box_name, source, year, first, last):
    out = FIRMS_DIR / box_name / f"{source}_{year}.csv.gz"
    if out.exists():
        return "exists"
    box = BOXES[box_name][0]
    header, body, n_rows = None, [], 0
    for start, days in year_chunks(year, first, last):
        text = firms.area(source, box, start, days)
        lines = text.splitlines()
        if lines:
            if header is None:
                header = lines[0]
            elif lines[0] != header:
                raise RuntimeError(f"Column header changed in {box_name} {source} {start}: {lines[0]}")
            body.extend(lines[1:])
        n_rows += max(len(lines) - 1, 0)
        log_request({"retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                     "box": box_name, "source": source, "start": start.isoformat(), "days": days,
                     "empty_body": text == "", "rows": max(len(lines) - 1, 0)})
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as f:
        if header is not None:
            f.write(header + "\n")
            f.write("\n".join(body) + ("\n" if body else ""))
    tmp.replace(out)
    return f"{n_rows:,} rows"


def save_missing_days(today):
    """FIRMS' own list of days with missing satellite data (public, no key needed)."""
    r = requests.get(f"{API}/api/missing_data/?action=fetch_data",
                     headers={"X-Requested-With": "XMLHttpRequest"}, timeout=120)
    r.raise_for_status()
    rows = re.findall(r"<tr>(.*?)</tr>", r.json()["html"], re.S)
    out = []
    for row in rows:
        cells = [re.sub(r"\s+", " ", c).strip() for c in re.findall(r"<td>(.*?)</td>", row, re.S)]
        for (d, sat), kind in [(cells[0:2], "SP"), (cells[2:4], "NRT")]:
            if d:
                out.append({"date": d, "satellite": sat, "data_type": kind})
    df = pd.DataFrame(out).sort_values(["data_type", "satellite", "date"])
    df.to_csv(FIRMS_DIR / f"missing_days_{today:%Y%m%d}.csv", index=False)
    return df


def check_site_coverage():
    """List study-country flare sites that fall outside every box."""
    sites = pd.read_csv(PROCESSED / "flare_sites.csv")
    sites = sites[sites["in_study"] | sites["iso3"].eq("SAUKWTNZ")]
    inside = pd.Series(False, index=sites.index)
    for (w, s, e, n), _ in BOXES.values():
        inside |= sites["latitude"].between(s, n) & sites["longitude"].between(w, e)
    return sites[~inside]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sensor", choices=list(SENSORS), default="snpp")
    ap.add_argument("--boxes", nargs="*", choices=list(BOXES),
                    help="default: all boxes (Suomi-NPP) or all but the IRQ proof-run box (NOAA-20)")
    ap.add_argument("--plan", action="store_true", help="print the plan and exit")
    args = ap.parse_args()
    sp, nrt = SENSORS[args.sensor]
    if not args.boxes:
        args.boxes = [b for b in BOXES if args.sensor == "snpp" or b != "IRQ"]
    ensure_dirs()
    FIRMS_DIR.mkdir(parents=True, exist_ok=True)

    missed = check_site_coverage()
    print(f"study flare sites outside all boxes: {len(missed)}")
    if len(missed):
        print(missed[["site_id", "country", "latitude", "longitude", "segment", "type"]].to_string(index=False))

    firms = Firms(get_firms_key())
    avail_text = firms.availability()
    today = datetime.now(timezone.utc).date()
    (FIRMS_DIR / f"data_availability_{today:%Y%m%d}.csv").write_text(avail_text, encoding="utf-8")
    avail = parse_availability(avail_text, (sp, nrt))
    missing = save_missing_days(today)
    sat = missing[missing["satellite"].str.contains(MISSING_LABEL[args.sensor], regex=False)]
    print(f"FIRMS lists {len(sat)} {args.sensor} days with missing data "
          f"({', '.join(f'{k}: {v}' for k, v in sat['data_type'].value_counts().items())})")
    ranges = plan_ranges(avail, today, sp, nrt)
    for s, a, b in ranges:
        print(f"{s}: {a} .. {b}")
    if args.sensor == "snpp" and avail[sp][0] > date(2012, 1, 31):
        raise SystemExit("VIIRS_SNPP_SP does not reach back to January 2012 - stopping (the study starts in 2012).")

    n_req = sum(len(list(year_chunks(y, a, b))) for _, a, b in ranges for y in range(a.year, b.year + 1))
    print(f"requests per box: {n_req}; boxes: {args.boxes}; "
          f"est. {n_req * len(args.boxes) * MIN_SECONDS_BETWEEN / 3600:.1f} h at {MIN_SECONDS_BETWEEN}s/request")
    if args.plan:
        return

    for box_name in args.boxes:
        print(f"== {box_name}: {BOXES[box_name][1]}", flush=True)
        for source, a, b in ranges:
            for year in range(a.year, b.year + 1):
                t0 = time.time()
                res = download_box_year(firms, box_name, source, year, a, b)
                if res != "exists":
                    print(f"  {box_name} {source} {year}: {res} ({time.time() - t0:.0f} s)", flush=True)
    print("done")


if __name__ == "__main__":
    main()
