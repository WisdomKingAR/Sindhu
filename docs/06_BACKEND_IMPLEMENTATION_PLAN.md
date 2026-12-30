# 06 — Implementation Plan

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

Team: 4 people, 3-4 hours a day each until 4 January, mostly working with an AI assistant. Everyone must be able to explain the code they submit. Dates are targets, not measured estimates.

## Part A — Round 1 (28 Dec to 2 Jan)
**Changed 27 Dec:** tables are loaded from `data/tables/`, and the planner is built and scored before the executor. Steps run back to back; the dates below are not followed, except the 2 January submission.

| Date | Work | Done when |
|---|---|---|
| 28 Dec | Get Maharashtra tables (INGRES export, or state/national report PDF). Find the unit type for each year. Ask organisers the questions in 01 §7. Write the 15 core test questions in three languages and the 12 extra rows (12) | Files saved with source URL and date |
| 29 Dec | Extract Maharashtra, hand-check 10 talukas and the state total | **Go / no-go tonight** |
| 30 Dec | Schema, executor (value, rank, compare), `llm.py`, planner | One English question works end to end |
| 31 Dec | Run the test for en, hi, mr. Category change if a second comparable year exists. One Arabian Sea profile chart | Counts written down, including failures |
| 1 Jan | Deck (13), screenshots, short screen recording as backup | PDF exported, 7 slides or fewer |
| 2 Jan | Review, submit on Unstop, present online | Submitted |

**Go / no-go:** go if Maharashtra taluka rows for at least one year are loaded and pass the hand check. If not, switch to PS31 (CivicFix) that night. A missing second year only drops the change view.

## Part B — Finale build (5 to 20 Jan)
Singularity 2.0 final is 16-17 January, so plan nothing important on those days.

| # | Task | Done when |
|---|---|---|
| 1 | Gujarat and Karnataka ingest, then Goa and Kerala | State totals match the reports |
| 2 | Aliases for all loaded places in local scripts | Nashik/Nasik/नाशिक match |
| 3 | Full ARGO ingest; profile, timeseries, float_map | No QC 3/4 rows |
| 4 | Frontend (prompt 07) | Every response type renders |
| 5 | Narrator, templates, guard | Injected digit is rejected |
| 6 | Follow-ups, clarify, refuse; beta languages with the machine-translated check | Test re-run, per language; weak ones switched off |
| 7 | Cache, rate limit, errors, security tests | Checklist in 09 passes |

**Feature freeze:** 18 January. 19-20: clean-up, documentation, backups. Finale: 21 January.

## Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
sqlite3 data/sindhu.db < ingest/schema.sql
python ingest/ingest_assessments.py
python ingest/ingest_argo.py
uvicorn app.main:app --port 8000
```

`requirements.txt`
```
fastapi
uvicorn[standard]
pydantic
pydantic-settings
sqlalchemy
google-genai
rapidfuzz
pandas
openpyxl
pdfplumber
argopy
xarray
pyarrow
python-dotenv
pytest
httpx
```
Pin exact versions once it works (`pip freeze > requirements.lock`).

## ARGO download (untested starting point)
```python
from argopy import DataFetcher
# lon_min, lon_max, lat_min, lat_max, pres_min, pres_max, start, end
box = [60, 77, 6, 24, 0, 500, "2026-09-01", "2026-12-01"]
ds = DataFetcher(src="erddap", mode="standard").region(box).to_xarray()
ds.to_dataframe().reset_index().to_parquet("data/argo_as.parquet")
```
Fetch month by month; large requests time out. Check which columns `standard` mode returns (especially data mode) before writing the ingest. Cite https://doi.org/10.17882/42182.

## INGRES data
We found no documented public API. Try, in order: report export from https://ingres.iith.ac.in (check it loads and what it downloads); state reports from GSDA and CGWB (PDF, links in DATA_LINKS.md; GSDA now lists a Maharashtra 2024 report); the 2024 state CSVs at https://data.opencity.in/dataset/national-compilation-on-dynamic-ground-water-resources-of-india-2024 (a third-party copy: check it against the official PDF and check how detailed it is).
