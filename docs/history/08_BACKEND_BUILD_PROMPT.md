# 08 — Backend Build Prompt

Copy everything below into your AI coding tool. Attach 02, 03, 04, 06 and 09.

---

You are a senior Python backend engineer. Build the Sindhu API with FastAPI, Pydantic, SQLAlchemy and SQLite, portable to Supabase Postgres later.

**Rules**
1. The LLM never produces a number. It only returns a QueryPlan and words sentences with placeholders that code fills.
2. Follow the schema (02 §4), plan (02 §5), API (02 §6), domain rules (02 §7) and layout (04).
3. All SQL is parameterised, portable, and written as fixed templates. No text-to-SQL.
4. Validate LLM output with Pydantic (`extra="forbid"`). One retry, then clarify.
5. Recompute stage % from sums. Never average percentages. Never invent or fill missing data.
6. All LLM calls go through `llm.py`; model and key come from env. Use the `google-genai` SDK with a JSON response schema and a 20 s timeout. Check the current SDK docs.
7. Apply every rule in 09.

**Planner instructions to write into `planner.py`:** give the metric definitions, intent list, schema, previous plan, and 8-10 examples in English, Hindi, Marathi and Romanised Hindi/Marathi (never copied from `tests/gold_questions.jsonl`). Questions may also arrive in Gujarati, Kannada, Konkani or Malayalam; set `language` accordingly. Require JSON only. Ask to clarify when a needed place or year is missing. Refuse forecasts, causes, village water depth and legal advice.

**Narrator:** 1-2 sentences in the user's language using only the placeholders given (04 §5). No digits. Run the guard, fill the values; on failure use a template sentence (checked templates exist for en, hi, mr; use English otherwise and say so in `warnings`). Follow "Beta languages" in 02 section 7 for gu, kn, kok and ml. Compare, trend and category change always use templates.

**Order:** follow 06. After each step run the tests and show the result before moving on.

**Tests required:** executor totals on a small fixture; place matching including Devanagari; guard with an injected digit, an unknown placeholder and a missing placeholder; category change with mixed unit types; a beta language switched off; English sentence present beside a beta answer; refusal; ambiguous place; request validation; rate limit; gold set with a printed score per language (LLM tests skipped without a key).

Fixture data is for tests only and must never be shown as real. If something is uncertain or untested, say so.
