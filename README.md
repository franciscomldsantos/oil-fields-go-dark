# Did the oil fields go dark?

This project tests whether night-time heat from gas flares, seen by the VIIRS satellites (NASA FIRMS), predicts the
monthly crude oil output of 15 large producers in 2012-2026, and whether it revealed the 2026 Gulf shut-ins. It
compares a fixed-effects regression, a random forest, a neural network and Gaussian processes against the naive
forecast "output stays at its last reported value" (paper: `paper.pdf`, LaTeX source in `paper/`; recording:
*link to be added*).

## Install

Python 3.10 or later (tested with 3.13.9):

    pip install -r requirements.txt

## Run

Run everything from the project folder, in this order. Scripts: `python code/<name>.py`. Notebooks: open them in
JupyterLab and run all cells, or `python -m nbconvert --to notebook --execute --inplace code/<name>.ipynb` (with the
same `python` as the scripts, so the notebooks use the packages you installed).

**Quick path (Nuvolos workspace, about 15 minutes; no key needed).** The FIRMS detections are already in
`data/processed/firms/`, so the satellite download is skipped:

| Step | What it does | Time |
|---|---|---|
| `01_flare_sites.py` | downloads the EOG flare-site files, builds the site list | about 3 min |
| `04_jodi.py` | downloads JODI crude production | under 1 min |
| `05_eia.py` | downloads EIA production estimates, US state production, oil prices | under 1 min (90 MB download) |
| `06_us_areas.py` | downloads Census state boundaries, places US flare sites in EIA areas | under 1 min |
| `07_build_monthly.py` | builds the monthly panels from `data/processed/` | about 1 min |
| `08_report.py` | writes `docs/data_report.md` | seconds |
| `09_regression.ipynb` | regression with country fixed effects (main answer) | under 1 min |
| `10_trees_nn.ipynb` | random forest and neural network | about 3 min |
| `11_gaussian_process.ipynb` | Gaussian processes, the 2026 shut-ins | about 3 min |
| `12_robustness.ipynb` | EIA, NOAA-20, no seasonal adjustment, US states | under 1 min |
| `13_figures_tables.ipynb` | every figure and table of the paper | under 1 min |

`code/quicktest_kwt_sau.py` is the earlier Kuwait-Saudi test (separate download, needs the key) that the
observed-night rule was checked against; its outputs are in `data/processed/quicktest_kwt_sau_*`.

**Full path (about 8 hours; needs a free FIRMS key).** Also run `02_firms_download.py` (about 7 hours, rate-limited)
after step 01, once with `--sensor snpp` and once with `--sensor noaa20`, then `03_firms_process.py` (about 15 minutes),
before step 04. The key is a free FIRMS "MAP_KEY" (<https://firms.modaps.eosdis.nasa.gov/api/map_key/>): put the line
`FIRMS_MAP_KEY=your_key` in a file named `.env` in the project folder. It is read by `code/helpers.py` and never
printed or saved.

Times are from a laptop (12 threads, 7.4 GB memory). Nothing needs a GPU or any resource beyond the workspace.
Random seeds are fixed. JODI and EIA publish new months and revise old ones every month. The analysis keeps only the
months used in the paper (JODI to August 2026, EIA to June 2026; `LAST_MONTH` in `code/helpers.py`), and a download
that differs from the files used for the paper (hashes in `docs/download_manifest.csv`) prints a note, since small
differences in the numbers would then come from revised data.

## Outputs

- `data/processed/`: flare-site matches (`firms/detections_*.csv.gz`), the observed-night table, the monthly panels
- `docs/data_report.md` (data checks), `docs/data_notes.md` (every data decision), `docs/decisions.md` (modelling choices)
- `results/` (result tables), `figures/` (paper figures), `paper/tables/` (paper tables), `paper/main.tex`

## Data and licences

| Source | Licence | In this repository |
|---|---|---|
| NASA FIRMS, VIIRS 375 m active fires (Suomi-NPP, NOAA-20) | open (CC0) | processed detections; raw files re-downloadable with `02` |
| EOG flare sites (Payne Institute, Colorado School of Mines) | no licence stated | no: `01` downloads them |
| JODI-Oil World Database | all rights reserved | no: `04` downloads it |
| EIA production statistics | public domain | processed files |
| EIA Brent and WTI prices (Thomson-Reuters) | copyright | no: `05` downloads them; context figure only |
| US Census state boundaries | public domain | no: `06` downloads them |

URLs, retrieval dates and citations are in `docs/sources.md`.
