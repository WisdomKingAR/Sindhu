# Sindhu

Ask about groundwater in Maharashtra and the Arabian Sea in English, Hindi or Marathi, and get an
answer with a chart and its source. Built by team VAST for Webathon 3.0 (problem statement PS38).

The language model never produces a number. It picks what kind of question it is from fixed choices,
code finds the places and years, a fixed SQL query reads the figures, and every data answer shows the
source, period and link.

## What it answers
- Groundwater assessments for Maharashtra: stage of extraction, recharge, categories, comparisons,
  rankings and changes over 2023 to 2025.
- Water depth from sensors, by district.
- Arabian Sea temperature and salinity from Argo floats.

It refuses forecasts, causes, other states and anything outside these.

## Limits
- Maharashtra only so far.
- Gujarati, Kannada, Konkani and Malayalam answers are machine translated and marked beta.
- Data comes from published report PDFs. There is no INGRES integration.
- Hindi and Marathi wording has not had a confirmed speaker check.

## Measured
300 test questions, 100 per language, one run each on 29 December 2026. This counts whether the exact
query plan was chosen, not whether every figure in the answer was checked.

| Out of 100 | English | Hindi | Marathi |
|---|---|---|---|
| Gemini (default) | 89 | 88 | 85 |
| Our trained Qwen3-0.6B, on a laptop, no backup | 81 | 76 | 69 |

Details and likely ranges: [docs/16_LOCAL_PLANNER.md](docs/16_LOCAL_PLANNER.md).

## Run it
Needs Python 3.12, Node, and a Gemini API key. These steps have not been tried on a fresh clone.

Backend, from `backend/`:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env        # then fill in GEMINI_API_KEY and GEMINI_MODEL
.venv\Scripts\python.exe -m ingest.ingest_assessments
.venv\Scripts\python.exe -m ingest.ingest_argo
.venv\Scripts\python.exe -m ingest.ingest_levels
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Frontend, from `frontend/`:

```powershell
npm install
npm run dev
```

Voice input, translation and the local planner are optional. See `docs/14`, `docs/15` and `docs/16`.

## Test
`python -m pytest` in `backend/`, `npm test` in `frontend/`.

## More
[docs/README.md](docs/README.md) lists the specifications. This project was built with AI coding tools.
