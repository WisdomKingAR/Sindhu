# 12 — Evaluation

This is the evidence on the slide. It only counts if the test is honest.

## Two files
- `dev_questions.jsonl`: used to tune the prompt.
- `gold_questions.jsonl`: 57 rows, written **before** the planner prompt, never pasted into it.

## Core set: the same 15 questions in English, Hindi and Marathi (45 rows)
Write each in English, then have someone who speaks the language write it naturally. All three versions share one expected plan, so a gap between languages comes from the language and not from easier questions.

| Group (per language) | Count |
|---|---|
| Groundwater, answerable | 7 |
| Ocean, answerable | 3 |
| Must refuse or clarify: a forecast; a place outside the five states; a year we do not hold; a variable we do not hold; an ambiguous question | 5 |
| Total | 15 |

## Extra set: how people really type (12 rows)
Rewrite core questions, keeping the same expected plan. Include at least two refuse or clarify cases.

| Style | Hindi | Marathi |
|---|---|---|
| Romanised | 3 | 3 |
| Code-mixed (Devanagari with English terms such as "stage of extraction") | 3 | 3 |

Have someone who did not write the prompt write some rows in both sets.

## Format
```json
{"q": "Which districts in Maharashtra extract the most groundwater?", "lang": "en", "expect": {"action": "query", "intent": "rank", "metric": "extract_total_ham", "places": [{"level": "state", "name": "Maharashtra"}]}}
```

## What counts as correct
Action, intent, metric, matched places, years and basin all equal the expected plan. No half marks.

For the 7 answerable groundwater questions also record the expected **value**, copied by hand from the official report, and compare it with the answer. A correct plan on a wrong table is a wrong answer.

## Reporting
- Report counts per language ("13 of 15"), not one blended percentage.
- Report the Romanised and code-mixed rows on their own line, never mixed into the core scores.
- With 15 questions, one miss moves the score by about 7 points. Say it is a small test.
- Score strictly: a query that runs is not a correct answer.
- Report wrong refusals separately from missed refusals.
- If a failure is fixed by changing the prompt, the question has been used for tuning. Say so, or write fresh ones.

## Machine-translated check (gu, kn, kok, ml)
No speaker, so this tests understanding only.
1. Take 10 English core questions with their expected plans (mix of groundwater, ocean, refusal).
2. Translate them with a different tool from the planner model (for example Sarvam Translate or IndicTrans2), so the model is not reading its own translation.
3. Run the planner. Count correct plans per language.
4. Under 8 of 10: switch that language off. The threshold is our own choice, not a standard.

Report it only as "machine-translated input, not checked by a speaker". A miss may be the translator's fault, and a pass says nothing about real users' phrasing or about our answer wording.

## The 300 question exam (28 Dec)
`backend/tests/exam_questions.jsonl` holds 100 cases, each in English, Hindi and Marathi, so the three
scores compare like with like. 25 Hindi and 24 Marathi questions are in Roman or mixed script. Each
language has 16 that should be refused and 4 that should be asked back.

- The expected plan is written by code in `backend/training/golden_cases.py`. The wording was written by
  an AI assistant (not Gemini, the model under test). A second AI (Sarvam chat) marked
  `backend/tests/exam_review.csv` on 29 Dec: 199 of 200 lines passed and one Marathi line was fixed.
  That is not a speaker check. Put any later corrections in `golden_cases.py`, then run
  `python -m training.make_golden`.
- It is checked against the training lines, the prompt examples and the other test files for near copies.
- Never train on it or tune the planner to its mistakes.
- It scores the plan, not the figures in the answer. No model has been run on it yet.

Score it from `backend/`:

    python -m app.features.planner.score --file tests/exam_questions.jsonl

The report gives each language out of 100 with its likely range (95%). It uses the planner set in
`backend/.env`. With Gemini, 300 questions count against the free limit; `--delay` spaces them out.
