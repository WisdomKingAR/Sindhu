# 00 — Decisions, Risks and Changes

Updated 31 Dec 2026.

## Decisions
| Decision | Detail |
|---|---|
| Problem statement | PS38, conditionally: open to a better case. Go / no-go on the night of 29 Dec, fallback PS31 |
| Area | Maharashtra, Goa, Karnataka, Gujarat, Kerala (confirmed 27 Dec). Arabian Sea Argo |
| Languages | Design for 7, show measured results for en, hi, mr. No speaker for gu, kn, kok, ml: follow the worst-case plan |
| Name | Sindhu |
| Dropped | Hormuz / Pakistan angle; "our model finds new research results" |

## Decided 27 Dec
- **Go** on PS38, Maharashtra first. The ten-row hand check matched (read from the page images by an AI assistant).
- AI coding tools: allowed. Hosted LLM APIs and internet at the finale: allowed. (Reported by the team.)
- Reusing the Round 1 prototype at the finale: we think **not** allowed. Not confirmed.
- Round 1 text: en, hi, mr. Beta languages, LLM narrator, map and follow-ups are left for later.
- The planner is built and scored before the executor.
- Speech to text, translation and text to speech: Indian open models from Hugging Face. Exact models not chosen; this laptop has no graphics card.
- Code is organised by feature (docs/04 and 05).
- Planning uses fixed choices on `gemini-decision-2`, and code finds places and dates. The text model (`gemini-helium`) was often overloaded on our key. It stays available with `PLANNER=generate` (docs/02 section 5a).
- Salinity from Argo float 2902203 is left out of ocean answers, with a note (surface mean about 21 against about 36 overall, although flagged good). Its temperature is kept.
- After two reviews of wrong or incomplete answers: anything asked that we cannot apply is said, asked about or refused. The rules are in docs/02 section 5a.
- A category change question lists talukas that moved into or out of the category, and says so.
- Repeated taluka names show their district, for example "Khed (Pune)". Comparing places whose units were assessed in different ways adds a note.
- `GET /api/export.csv` is removed from the TRD. It was never built.
- New Hindi and Marathi sentences and place spellings from this round were written with AI help and still need a speaker's check.

## Strongest argument against this direction
- Both halves have been built before. INGRES chatbot was SIH 2025 PS 25066 (an unofficial tracker shows 80 submissions) and ARGO chat projects exist on GitHub, some with multilingual answers and source tracing.
- "Unified" is mostly one screen: inland groundwater and offshore floats have no link we can show.
- The data is the risk: no documented API, PDF extraction, unit types that differ.
- PS31 would reuse CivicFix and be safer to finish.

## Case for it
- Clear users and a real access problem, with public data and software only.
- The team has the skills (pandas, SQL, FastAPI, React, PDF tables, Hindi and Marathi).
- A measured, honest test and a west-coast focus are things we can defend in front of judges.

## Differentiators we can try to earn
One assistant for both datasets; western focus; accuracy and refusal counts per language; view of units that changed category; Konkani. None of these is proven until built. The design itself is not new (RELATED_WORK.md). We are not adding a separate refusal classifier or a transliteration step for Round 1: the test set measures refusals and Romanised input first.

## What changed from the first draft
| Change | Why |
|---|---|
| West-coast scope and 7 languages | Team decision |
| New `category_change` intent, `assessed_as` column | A view worth showing, and unit types are not uniform |
| Narrator uses placeholders | The old guard checked that a number existed, not that it belonged to that place; a minus sign was also ignored |
| Digit translation table removed | Python already reads other Indian scripts' digits |
| Test values are per state | National totals cannot match a five-state load |
| Held-out test set, counts per language | Prompt examples must not leak into the score |
| Dated plan replaces the 24-hour plan | Real dates: deck 2 Jan, finale 21 Jan |
| Wider ARGO box (60-77 E, 6-24 N) | Cover the Kerala to Gujarat coast |
| Map tiles allowed in CSP, map kept regional | Tiles would be blocked; national borders are sensitive |
| Evaluation and deck docs added | The deck is the next deadline and had no document |

## Not verified
- INGRES portal: did not load for us on 27 Dec (DNS error). We use the report PDFs.
- Maharashtra, Karnataka, Gujarat and Goa taluka tables are extracted and match report totals. The team's 10-taluka hand check is pending (due 29 Dec).
- Kerala 2024 (152 blocks, unit is block) and Maharashtra 2025 (359) extracted 27 Dec. Category counts for all five states match the CGWB block-wise lists. Ocean data still not downloaded.
- Gemini quality in Gujarati, Kannada, Konkani, Malayalam.
- argopy snippet and all code here: written, not run against live data.

## Worst case: gu, kn, kok, ml have no speaker
| What can go wrong | What we do |
|---|---|
| The question is misunderstood | Machine-translated check (12). Under 8 of 10 correct plans: remove that language from the menu |
| The answer sentence is wrong or odd | Always show the English template sentence beside it, labelled "not checked by a speaker". Numbers come from code in both |
| Konkani is read as Marathi or Hindi (shared script) | The chosen menu language wins over detection |
| It breaks on the day | `BETA_LANGUAGES` in `.env` switches each one off without a code change |
| A judge who speaks it finds an error | Say it is unchecked before they try it. Claim measured results for en, hi, mr only |
| We are told four beta languages look like padding | Drop them from the menu and list them as next steps |

## Open
No team questions open. Organiser questions are in 01 section 7.

## Found by using the app, 27 Dec
- A word close to a held place name (score 85 or more) is asked about, never dropped as an ordinary word. "jalgoan" had been read as "jal" (water) and the whole state was answered.
- Ocean readings were downloaded to about 500 dbar. For a depth of 495 to 500 dbar, a profile that stops up to 5 dbar short counts with its deepest measured reading, and the answer says so. Nothing is estimated beyond a reading. The Hindi and Marathi sentence for this is not yet checked by a speaker.
- A plain request for a place's details ("give water details of Satara") is read by code, not the model, and answered with the stage, category, recharge, extractable water and use by sector. It applies only when every other word is on a fixed list, so "rainfall details" is still refused. Hindi and Marathi wording is not yet checked by a speaker.
- Naive questions ("hello", "what is semi-critical?", "explain in simple words") get fixed sentences chosen by code, with no model call. Volumes are shown as crore litres (1 hectare metre is exactly 1 crore litres), and "stage of extraction" is worded as the share of usable water pumped. Hindi and Marathi wording is not yet checked by a speaker.
- Water level (28 Dec): 2026 sensor readings from the National Water Data Portal. Kept only 0 to 100 m below ground (69,557 readings left out), one value per sensor per day. District level only, never mixed with assessment figures. Change since May compares the same sensors; weeks with under half the usual sensors are not drawn. Recognised by words, with no model call.
- Refresh (one command each, from backend/): `python -m ingest.ingest_levels --refresh` and `python -m ingest.ingest_argo --start 2026-12 --end 2026-12 --refresh`. Since 31 Dec, `python -m ingest.update` does both with checks (each agency keeps at least 99% of rows and 98% of sensors and never ends earlier; an ocean month keeps 90% of profiles), and with `AUTO_UPDATE=true` the app runs it weekly as a separate process. The data is replaced only if the checks pass. A sensor counts as recent within 14 days of the newest reading (was 7: the state agency publishes about a week behind, which dropped half the sensors and changed district depths). 2026 ocean data at 27 Dec: 2,138 profiles from 78 floats up to 27 Dec, mostly read from the GDAC files because ERDDAP returned 503.
- Answers in everyday words (28 Dec): a statewide question about reserves and stressed or well-off districts gets state totals, five districts at each end and the rating counts, chosen by words with no model call. Water level and ocean sentences no longer use dbar, PSS-78, "middle value" or "profiles". Hindi and Marathi not yet checked by a speaker.
- Forecast test, water level (28 Dec): `python -m research.backtest_levels`. A district October depth, method chosen on 1995 to 2014, missed by 0.95 m on 2015 to 2025 against 1.00 m for "same as last year", and was closer in 54% of district-years. Too small a gain to show; not in the app or deck.
- Forecast test, sea surface temperature (28 Dec): `python -m research.backtest_sea`, Argo readings in the top 10 dbar, 2005 to 2026. One month ahead, "usual for the month plus half the latest surprise" missed by 0.26 C on 2019 onwards against 0.44 C for "same month last year" (0.38 C for the plain 10-year usual), closer in 64% of 96 months, 76% of misses inside the 80% range. Twelve months ahead: 0.39 against 0.44. Averages of wherever floats happened to be, not a fixed place. Not in the app or deck.
- Deck figures checked by AI (28 Dec): slide counts match `backend/data/sindhu.db`; the 2024 category totals (302, 41, 7, 8, 1) match the GSDA 2024 report text; Raver 135.34% and Yawal 109.48% match page 85 of the 2025 report. Water sensor and Argo counts were checked against the database only. No person has checked them. Changed: the deck said Hindi and Marathi voice input, but Marathi has not been run on real Marathi audio, so it now says so.
- Local planner (28 Dec): trained on Kaggle, scored 20/30 en, 19/30 hi, 17/30 mr against Gemini's 27, 26, 27, at about 2 s a question. Gemini stays the default. Numbers and misses in `docs/16_LOCAL_PLANNER.md`.
- Local planner, second model (28 Dec): 36/45 on the fresh questions against 23/45 for the first and 44/45 for Gemini. Still below the gate, so Gemini stays the default.
- Symbol (28 Dec): three river strands forming an S with the dot of सिंधु, in frontend/public/favicon.svg. Used in the app header and the demo video. The deck shows it on the cover.
- Exam set (28 Dec): 300 questions, 100 per language, in `backend/tests/exam_questions.jsonl`, because 15 per language is too few to judge accuracy. Wording checked by a second AI (Sarvam, 29 Dec), not confirmed by speakers. See docs/12.
- Exam results (29 Dec): exact plan out of 100 in en, hi, mr: Gemini 89, 88, 85; trained Qwen alone 81, 76, 69. Gemini stays the default. Details in docs/16.
- Fixed after the exam (29 Dec): Hindi and Marathi water depth questions, and words for ocean floats read as a district. The published scores are from before the fix.
- Estimates and CSV (31 Dec): the app now gives two tested estimates, reversing the 28 Dec choice to keep them out. Sea surface temperature, January 2027 (missed 0.26 C against 0.44 C) and district water depth, October 2027, two years ahead (missed 1.04 m against 1.27 m, 75% inside the range). Built by `python -m ingest.build_estimates`, asked for by words in code, no model. Not rebuilt by the weekly update. Each chart or table can be downloaded as CSV.
- Web answer (31 Dec), off by default: with `WEB_FALLBACK=true`, a refusal for a measurement we do not hold also shows a Groq browser search answer, on a separate card marked as written by AI and not checked. Not for forecasts, causes, advice, or water quality and safety. In tests it gave 1,243 mm and 558.5 mm for the same rainfall question from two models, and called nitrate within limits while a cited page reported contamination. Those figures are not ours and are not measured for accuracy, so the data claims do not cover them.
