# Handoff

## Status on 29 Dec 2026
The app is built and runs: see README.md. Decisions and results are in docs/00.
Next: upload the deck before 2 January, Round 1 presentation on 2 January (6 minutes and 4 of
questions). Still open: a speaker check of Hindi and Marathi, answer values checked against the
reports, and states other than Maharashtra.

Everything below is the first handoff, written on 27 December before any code, kept as history.

---

# Handoff to Claude Code (written 27 Dec 2026)

## Where things stand
Ready: specs (docs/), taluka/block tables (data/tables/), source PDFs (data/reports/, data/blockwise_lists/), papers, deck template (event/).
Not started: any code.
`earlier_drafts/` is superseded. Do not build from it.

## Dates
- 28 Dec: ask organisers (docs/01 section 7); write the test questions (docs/12).
- 29 Dec night: go / no-go. Fallback PS31 (CivicFix).
- 30 Dec: schema, executor, llm.py, planner. 31 Dec: tests and one ocean chart.
- 1 Jan: deck, max 7 slides, PDF. 2 Jan: Round 1 online. 5 Jan shortlist. 21 Jan finale.

## Open before building
1. Hand check: data/tables/hand_check_10_talukas.csv against data/reports/Maharashtra-GWRE-2024.pdf (page given). A person does this. Also check the state total. It decides go / no-go.
2. Organiser question: are AI coding tools allowed, and may this code be reused at the finale? Unanswered. Ask before writing much.
3. Ocean data: not downloaded. The browser link we built returned an error. Step A below.

## Traps in the data
- Columns of all_states_taluka.csv: state, year, district, unit, assessed_as, recharge_total_ham, extractable_ham, extract_irrigation_ham, extract_industrial_ham, extract_domestic_ham, extract_total_ham, stage_pct, category. 1724 rows.
- category values: safe, semi_critical, critical, over_exploited, saline. 15 rows have no stage_pct.
- Kerala is by block. Maharashtra is computed by watershed and apportioned to talukas.
- Latest year differs: Maharashtra and Goa 2025; Karnataka, Gujarat, Kerala 2024.
- Maharashtra 2025 renames districts (Ahmednagar is Ahilyanagar, and others). Only 307 of 359 units match 2024 by name, so map districts before any change view. 2023 and 2024 match on all 353.
- blockwise_categories_2023_2025.csv has categories only, no figures. The schema in docs/02 does not yet say how to use it. Decide, do not guess.
- docs/02 stores year_label as text; the CSV has an integer year. Take the label wording from each report.
- docs/06 was written before the tables existed: skip its "get the tables" steps and load the CSVs.

## Order of work
A. Ocean: in a fresh virtual environment, try the argopy script in docs/06 for a small case first (one month, box 60-77 E, 6-24 N, top 500 dbar), then more. Show the columns returned and confirm how adjusted values and QC flags are handled. If it fails, show the exact error.
B. Load the groundwater CSVs into SQLite with the schema in docs/02, with source rows. Test totals against data/README.txt.
C. Write tests/gold_questions.jsonl from docs/12 before the planner.
D. Executor (value, rank, compare), then llm.py and planner, then one English question end to end (docs/08).
E. Frontend (docs/07), then security pass (docs/09).

## First message to paste into Claude Code
Read CLAUDE.md, HANDOFF.md, docs/00_DECISIONS_AND_CHANGES.md, docs/02_TRD.md and docs/06. Do not write code yet. Tell me what is unclear or contradicts the data, give the strongest reason this plan could fail by 2 January, and propose the first step only. Then wait.
