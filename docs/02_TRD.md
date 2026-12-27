# 02 — Technical Requirements (TRD)

## 1. Core rule
**The LLM never produces a number.** It turns a question into a query plan and may word a sentence with placeholders such as `{v1}`. Code fills every number, place and category, and produces charts and citations.

## 2. Stack
| Layer | Choice |
|---|---|
| Frontend | React + Vite + Tailwind CSS |
| Charts / map | react-plotly.js, react-leaflet |
| Backend | Python 3.12+, FastAPI, Pydantic |
| Database | SQLite (local) -> Supabase Postgres (later), via SQLAlchemy |
| Name matching | rapidfuzz |
| Ocean ingest | argopy, xarray, pandas |
| Groundwater ingest | pandas, openpyxl, pdfplumber |
| LLM | Gemini API through one `llm.py`. `PLANNER=decision` (default) uses `GEMINI_DECISION_MODEL`; `PLANNER=generate` uses `GEMINI_MODEL`. See section 5a |
| Speech to text, translation, text to speech | Indian open models from Hugging Face (AI4Bharat or Bodhan AI), chosen after a speed test. See section 2a |

Check the current model name and rate limits in Google AI Studio before building. Free-tier prompts may be used to improve Google products.

### 2a. Speech and translation
| Rule | Detail |
|---|---|
| Order | Built after one text question works end to end |
| Numbers | A translation model never sees a filled number or place. Translate the sentence with placeholders, check they survived, then fill |
| Speech to text | Show the transcript and let the user correct it before it is sent. Place names are easy to mishear |
| Hosting | Candidate models are gated: a team member accepts the terms and keeps the token in `.env` |
| Claims | Speech and translation quality is unchecked until tested. Name the model and its licence |

#### Where the models run
| Place | Runs | Used for |
|---|---|---|
| Laptop (CPU) | Small AI4Bharat models | Default, and the fallback in a live demo |
| Kaggle (GPU) | Larger Bodhan AI models, if they fit and load | Better quality when the session is up |

- One interface in `voice/` and `translate/`; a setting picks laptop or Kaggle.
- If Kaggle does not answer in time, use the laptop model, or show text only, and say so.
- A Kaggle address is public. It needs a secret token from `.env`, accepts only audio or text within size limits, and stores nothing.
- Untested: whether each model fits the Kaggle GPU, and how the laptop reaches the notebook.
- Read the Bodhan licence before serving its models: it restricts hosting for others, with an exception for academic users.

## 3. Non-functional requirements
| Area | Requirement |
|---|---|
| Latency | Median under 6 s; cached under 1 s |
| Availability | Works on one laptop; LLM outage gives cached or template answers |
| Accuracy | Stage % is recomputed from sums, never averaged |
| Security | See 09_SECURITY_STANDARD_PROMPT.md |
| Portability | Same SQL runs on SQLite and Postgres |
| Accessibility | Keyboard usable; categories shown with text, not colour alone |

The planner needs the LLM, so offline mode only answers cached questions.

## 4. Data model (SQLite; also valid on Postgres)
```sql
CREATE TABLE source (
  source_id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL,
  retrieved_on TEXT NOT NULL, note TEXT
);
CREATE TABLE unit (
  unit_id TEXT PRIMARY KEY, state TEXT NOT NULL, district TEXT NOT NULL,
  unit_name TEXT NOT NULL,  -- taluka or block
  unit_type TEXT, lat REAL, lon REAL
);
CREATE TABLE place_alias (
  alias TEXT NOT NULL, lang TEXT NOT NULL, level TEXT NOT NULL,
  state TEXT NOT NULL,
  district TEXT NOT NULL,  -- separates repeated taluka names
  canonical TEXT NOT NULL,
  PRIMARY KEY (alias, level, state, district, canonical)
);
CREATE TABLE gw_assessment (
  unit_id TEXT NOT NULL REFERENCES unit(unit_id),
  assessment_year INTEGER NOT NULL,  -- the report's 'as on' year
  recharge_ham REAL, extractable_ham REAL,
  extract_irrigation_ham REAL, extract_domestic_ham REAL,
  extract_industrial_ham REAL, extract_total_ham REAL,
  assessed_as TEXT,  -- unit the report computed on, e.g. watershed or taluka
  stage_pct REAL, category TEXT, source_id TEXT REFERENCES source(source_id),
  PRIMARY KEY (unit_id, assessment_year)
);
CREATE TABLE argo_profile (
  profile_id TEXT PRIMARY KEY, wmo TEXT NOT NULL, cycle INTEGER,
  time TEXT NOT NULL, lat REAL, lon REAL, basin TEXT NOT NULL,
  data_mode TEXT, source_id TEXT REFERENCES source(source_id)
);
CREATE TABLE argo_level (
  profile_id TEXT NOT NULL REFERENCES argo_profile(profile_id),
  pres_dbar REAL NOT NULL, temp_c REAL, psal REAL,
  PRIMARY KEY (profile_id, pres_dbar)
);
CREATE INDEX ix_unit_place ON unit(state, district);
CREATE INDEX ix_gw_year ON gw_assessment(assessment_year);
CREATE INDEX ix_argo_basin_time ON argo_profile(basin, time);
```
Times are ISO 8601 text in SQLite.

`unit.district` uses the 2025 district names. `unit_id` looks like `mh|ahilyanagar|karjat`. A bare name that is both a district and a taluka means the district, and the answer says so. A taluka name in two districts asks which one. `recharge_ham` is empty for Maharashtra 2023 and stays empty.

## 5. Query plan (contract between LLM and code)
```json
{
  "action": "query",
  "language": "en",
  "domain": "groundwater",
  "intent": "trend",
  "metric": "stage_pct",
  "places": [{"level": "district", "name": "Nashik", "state": "Maharashtra"}],
  "basin": null,
  "years": [2024, 2025],
  "date_from": null,
  "date_to": null,
  "category": null,
  "group_by": null,
  "limit": 20,
  "message": null
}
```
- `action`: `query`, `clarify`, `refuse`. A place or year we do not hold is refused
- A category count takes every unit, as the state report does, with a note. Ranking and comparing keep units with different `assessed_as` apart
- `group_by`: `district`, `unit` or null. What a rank or list is made of. `category`: the category asked for, or null
- Place `level`: `state`, `district`, `unit` (a unit also names its `district`). `years`: null means the latest year, and the answer says which
- `intent`: `value`, `compare`, `trend`, `rank`, `category_count`, `sector_split`, `profile`, `timeseries`, `float_map`, `coverage`, `side_by_side`, `category_change`
- `language`: `en`, `hi`, `mr`, `gu`, `kn`, `kok`, `ml`. The planner detects it; a chosen toggle overrides it
- `metric`: `stage_pct`, `extract_total_ham`, `recharge_ham`, `extractable_ham`, `temp_c`, `psal`

### 5a. How a plan is made
| Part | `PLANNER=decision` (default) | `PLANNER=generate` |
|---|---|---|
| Model | `gemini-decision-2`, Decisions API, one request, no retry, 10 s limit | `GEMINI_MODEL` writes the plan as JSON, one retry if it is not valid |
| Model decides | Only fixed choices: kind of request and refusal reason, language, domain, intent, metric, list of districts or talukas, category | Every field |
| Code decides | Places, years, months, limit, and anything that can be counted (two places are a comparison) | Place matching and what we hold |
| Doubt | Under 0.5 on the kind of request, the data, the kind of answer or the figure, we ask instead of guessing | The model chooses |

- Refusals are fixed sentences in en, hi and mr. The model writes no text.
- Talukas have no Devanagari spellings stored. The name is written in Latin letters and matched by sound, and the answer says how it was read. Irregular spellings (जावळी is Jaoli) are not found, and we ask.
- Follow-ups can change the place, year, month, figure or category. They cannot change the kind of answer.
- The Decisions API has no `store` option and its page gives no retention period. On the free tier Google may use the text to improve its products.

## 6. API
| Method | Path | Purpose |
|---|---|---|
| POST | /api/chat | Ask a question |
| GET | /api/catalog | Available states, years, basins, date range |
| GET | /api/export.csv?query_id= | Rows behind a chart |
| GET | /health | Status |

Request
```json
{"session_id": "uuid", "message": "Is groundwater in Nashik safe?", "language": "auto"}
```
`message`: 1-500 characters. `language`: `auto`, `en`, `hi`, `mr`, `gu`, `kn`, `kok`, `ml`.

Response
```json
{
  "type": "answer",
  "language": "en",
  "text": "string",
  "chart": {"kind": "bar", "x": [], "series": [{"name": "string", "y": []}],
            "x_label": "string", "y_label": "string", "invert_y": false, "thresholds": []},
  "map": {"points": [{"lat": 0, "lon": 0, "label": "string", "category": null}]},
  "sources": [{"title": "string", "url": "string", "period": "string", "retrieved_on": "string"}],
  "query": {"id": "string", "plan": {}, "sql": "string", "row_count": 0},
  "warnings": [],
  "suggestions": []
}
```
`type` is `answer`, `clarify` or `refuse`. `chart`, `map`, `query` may be null. Chart kinds: `stat`, `bar`, `hbar`, `line`, `stacked`, `profile`, `table`. For `profile`, x is the measured value, `y` is pressure and `invert_y` is true.

Errors: `{"error": {"code": "string", "message": "string"}}` with `VALIDATION_ERROR` (422), `RATE_LIMITED` (429), `LLM_UNAVAILABLE` (503), `NOT_FOUND` (404), `INTERNAL_ERROR` (500).

## 7. Domain rules
| Rule | Detail |
|---|---|
| Categories | Safe <=70; Semi-critical >70-90; Critical >90-100; Over-exploited >100 |
| Saline units | May have no stage value: show "not computed" |
| Units | ham at taluka/block level; 1 bcm = 100,000 ham |
| Assessment unit | Karnataka, Gujarat (taluka or urban area) and Goa report by taluka. Maharashtra assesses by watershed and apportions to talukas, in both 2023 and 2024. Kerala reports by block |
| Category change | Compare only rows with the same `assessed_as`. If it differs, show both values and say they are not directly comparable |
| Years | Store the assessment year from the report title (2023, 2024, 2025) and show it as "2024 assessment". Never convert it to a range |
| Boundaries | Units are redrawn between years: warn on trends |
| ARGO mode | A and D use `*_ADJUSTED`; R uses raw |
| ARGO QC | Keep flags 1 and 2 only |
| ARGO coverage | Floats are offshore. Never present a profile as coastal water, and never suggest it explains groundwater |
| Pressure | Decibars, close to but not equal to metres |
| Averages | Interpolate to standard levels first; show profile count |

### Beta languages
`BETA_LANGUAGES` (env, default `gu,kn,kok,ml`) lists the unchecked languages that are switched on. For these, `text` holds the local sentence followed by the English template sentence, and `warnings` says it is not checked by a speaker. A language not listed is answered in English with a warning. `GET /api/catalog` returns the list so the menu matches.

## 8. Test values
Check loaded rows against the **state** report for the same year, not national totals: we load only five states. Hand-check 10 random talukas and each state total.

National figures (2025 compilation) for context only: recharge 448.52 bcm; extractable 407.75; extraction 247.22; stage 60.63%; 6,762 units, 730 over-exploited. Source: https://cgwb.gov.in/GWRA/GWRA_2025.pdf
