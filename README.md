# Sindhu

Ask about groundwater in Maharashtra and the Arabian Sea in English, Hindi or Marathi, and get an
answer with a chart and its source. Built by team VAST for Webathon 3.0 (problem statement PS38).

The language model never produces a number. It picks what kind of question it is from fixed choices,
code finds the places and years, a fixed SQL query reads the figures, and every data answer shows the
source, period and link.

[Demo video](https://drive.google.com/file/d/1B6fJECWVpzEIjlEYcSECIW-b0zVrxAXY/view?usp=sharing)

## How it works
```mermaid
flowchart TD
  user(("User"))

  subgraph fe["Frontend (React)"]
    screen["Screen<br/>App.jsx, Composer"]
    state["Chat state<br/>useChat.js"]
    client["API client<br/>client.js"]
    results["Answer, chart, source<br/>ResultPanel, chartSpec.js"]
  end

  subgraph be["Backend (FastAPI)"]
    route["POST /api/chat<br/>chat/route.py"]
    voice["POST /api/voice/transcribe<br/>IndicConformer"]
    service["Chat service<br/>chat/service.py"]

    subgraph plan["Understand the question"]
      planner["Planner<br/>planner.py"]
      explain["Fixed replies, no model<br/>explain.py"]
      decision["Decision rules<br/>decision.py"]
      places["Find places<br/>scan.py, matcher.py"]
      model{{"AI model picks a choice<br/>Gemini, or our Qwen (off)"}}
    end

    subgraph ans["Fetch and word it"]
      ground["Groundwater<br/>fixed SQL"]
      levels["Water levels<br/>fixed SQL"]
      ocean["Ocean<br/>fixed SQL"]
      templates["Ready sentences<br/>en, hi, mr"]
      translate["Translate the answer<br/>IndicTrans2, beta"]
    end
  end

  db[("One SQLite file")]
  load["Loading scripts<br/>reports by hand, sensors and Argo weekly"]

  user -->|types or speaks| screen
  screen --> state --> client
  client -->|question| route
  client -->|audio| voice
  voice -->|text to check| client
  route --> service
  service --> planner
  planner --> explain
  planner --> decision
  decision --> places
  decision -->|only when needed| model
  service -->|valid plan| ground
  service --> levels
  service --> ocean
  ground --> db
  levels --> db
  ocean --> db
  load --> db
  ground --> templates
  levels --> templates
  ocean --> templates
  service -->|beta languages only| translate
  route -->|answer, chart, sources| client
  client --> state --> results
  results --> user
```

## What it answers
- Groundwater assessments for Maharashtra: stage of extraction, recharge, categories, comparisons,
  rankings and changes over 2023 to 2025.
- Water depth from sensors, by district.
- Arabian Sea temperature and salinity from Argo floats.

- A CSV download of the data behind a chart or table.
- Two tested estimates, plain averaging of past measurements:

| Estimate | Missed by, in past tests | A simple guess missed by |
|---|---|---|
| Arabian Sea surface temperature, January 2027 | 0.26 C | 0.44 C (same month last year) |
| District groundwater depth, October 2027 | 1.04 m | 1.27 m (repeat the last reading) |

The water estimate is only a little better than the simple guess, and uses hand measured dug wells,
which read much shallower than today's sensors. Build both with `python -m ingest.build_estimates`
from `backend/`.

It refuses other forecasts, causes, other states and anything outside these.

## What is where
| Folder | What is in it |
|---|---|
| `backend/app/` | The API. `core/` holds shared parts; `features/` has one folder per feature |
| `backend/ingest/` | Scripts that load the reports, sensor readings and Argo data into SQLite |
| `backend/tests/` | Tests, the test questions and the exam results |
| `backend/training/` | Makes the training lines and exam questions for our planner |
| `backend/research/` | The two forecast tests. The estimates reuse their methods |
| `frontend/src/` | The web page: chat, results, trust panels, voice |
| `data/tables/` | Tables taken from the published report PDFs |
| `docs/` | Specifications and decisions. `docs/history/` holds the early plans |
| `deck/` | Scripts that build the slides and the demo video |
| `kaggle/` | Notebooks for training and speech trials |

Inside `backend/app/features/`, a question passes through `chat`, then `planner` and `places`, then
`groundwater`, `levels` or `ocean`, then `answer`. `translate`, `voice` and `speech` are the optional
language parts.

## Data held
| Data | How much | Period |
|---|---|---|
| Groundwater assessments, Maharashtra | 1,071 rows for 359 talukas | 2023 to 2025 |
| Water level sensors | 1,616 sensors in 34 districts | January to 30 December 2026 |
| Argo profiles, Arabian Sea | 6,369 profiles from 113 floats | January 2023 to 30 December 2026 |

The optional web answer is off unless `WEB_FALLBACK=true` and `WEB_API_KEY` (a Groq key) are in `backend/.env`. Its words and figures are not checked; see `docs/00`.

With `AUTO_UPDATE=true` in `backend/.env`, the running app refreshes the sensor and Argo data once
a week, as a separate process, and keeps the old data if the new data fails its checks. By hand,
from `backend/`: `python -m ingest.update`. Assessments are yearly and are not automated.

The database is not in git. The loading steps below build it. Sources are in
[docs/DATA_LINKS.md](docs/DATA_LINKS.md).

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
[docs/README.md](docs/README.md) lists the specifications.
