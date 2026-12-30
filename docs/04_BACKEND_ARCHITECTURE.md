# 04 — Backend Architecture

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

## 1. Layout (by feature)
```
backend/
  app/
    main.py            # app, CORS, errors, mounts the feature routes
    core/              # config.py, db.py, llm.py, schema.py, ratelimit.py, cache.py
    features/
      chat/            # route and the steps of one question
      planner/         # question -> QueryPlan
      places/          # alias matching
      groundwater/     # queries.py (SQL), charts.py
      ocean/           # queries.py (SQL), charts.py
      answer/          # templates.py, narrator.py, guard.py
      voice/           # speech to text
      translate/       # translation of answers
      speech/          # read aloud (text to speech)
  ingest/  schema.sql  ingest_assessments.py  ingest_argo.py  aliases.csv
  tests/   one folder per feature, plus gold_questions.jsonl and dev_questions.jsonl
  data/    sindhu.db   (git-ignored)
  .env.example  requirements.txt
```
A folder is created when its feature is built.

## 2. Module rules
- Routes are thin. Each feature owns its code and tests.
- Only a feature's `queries.py` runs SQL. Only `core/llm.py` calls Gemini. Only `voice/`, `translate/` and `speech/` load speech and translation models.
- Features import from `core/`. One feature uses another only through its public functions.
- Table and column names come from a fixed map, never from user or LLM text.

## 3. Database layer
```python
# app/db.py
from sqlalchemy import create_engine
from .config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
```
Local: the API opens SQLite read-only. Ingest scripts use a separate writable URL.
```
DATABASE_URL=sqlite:///file:data/sindhu.db?mode=ro&uri=true
INGEST_DATABASE_URL=sqlite:///data/sindhu.db
```
Use `sqlalchemy.text()` with `:name` parameters so the same SQL works on both databases.

## 4. Example query
```sql
SELECT u.district,
       100.0 * SUM(g.extract_total_ham) / NULLIF(SUM(g.extractable_ham), 0) AS stage_pct,
       COUNT(*) AS units
FROM gw_assessment g JOIN unit u ON u.unit_id = g.unit_id
WHERE u.state = :state AND g.assessment_year = :year
  AND g.extractable_ham > 0 AND g.extract_total_ham IS NOT NULL
GROUP BY u.district
ORDER BY stage_pct DESC
LIMIT :limit;
```

## 5. Number guard
The narrator never sees a slot to type a number into. It gets placeholder names with labels (`{p1}` place, `{v1}` stage %, `{c1}` category) and returns a sentence using them. Code checks it and fills the values.
```python
import re

PLACEHOLDER = re.compile(r"\{([a-z]+\d+)\}")

def fill(text: str, slots: dict[str, str]) -> str | None:
    used = set(PLACEHOLDER.findall(text))
    rest = PLACEHOLDER.sub("", text)
    # \d also matches Devanagari, Gujarati, Kannada and Malayalam digits
    if used != set(slots) or re.search(r"[\d{}]", rest):
        return None  # use the template sentence
    return PLACEHOLDER.sub(lambda m: slots[m.group(1)], text)
```
**Limit:** the model can still word a relation wrongly ("higher" for lower) or spell a number in words. For compare, trend and category change, use template sentences where code picks the wording. The chart is the authority.

## 5a. Category change query
```sql
SELECT u.district, u.unit_name,
       a.category AS from_category, b.category AS to_category,
       a.stage_pct AS from_stage, b.stage_pct AS to_stage
FROM gw_assessment a
JOIN gw_assessment b ON b.unit_id = a.unit_id AND b.assessment_year = :year_to
JOIN unit u ON u.unit_id = a.unit_id
WHERE u.state = :state AND a.assessment_year = :year_from
  AND a.assessed_as = b.assessed_as
  AND a.category <> b.category
ORDER BY u.district, u.unit_name
LIMIT :limit;
```
Also report how many units were left out (present in only one year, no category, or different `assessed_as`). A change can come from method or boundary revisions, so say "category changed", not "water improved".

## 6. Sessions and cache
In memory: last valid plan per `session_id` (for follow-ups) and answers keyed by (normalised question, chosen language, previous plan). Both reset on restart, which is fine for one process.

## 7. Moving to Supabase
1. Create the project; run `ingest/schema.sql` in the SQL editor.
2. Load data by pointing the ingest scripts at Supabase.
3. Use the **pooler** host (direct host is IPv6-only). Copy the string from the dashboard:
   `postgresql+psycopg://USER:PASSWORD@POOLER_HOST:5432/postgres`
4. `pip install "psycopg[binary]"` and change `DATABASE_URL`.
5. Enable row level security on every table so the public Data API cannot read or write them.
6. Give the API a read-only role (`GRANT SELECT`), with a `SELECT` policy for that role, or it will see no rows.
7. Re-run all tests and total checks.

| Difference | Action |
|---|---|
| `REAL` is 4-byte in Postgres | Use `double precision` in the Postgres copy of the schema |
| Time stored as text | Use `timestamptz` |
| Free project may pause when idle | Open it before the demo |
