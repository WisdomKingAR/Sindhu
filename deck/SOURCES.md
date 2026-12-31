# Where every figure and claim in the deck comes from

Deck: `Sindhu_Round1.pptx` (and `.pdf`), built by `build_deck.py`.

## Rebuild
1. Start the api and web servers (`.claude/launch.json`).
2. `deck/.venv/Scripts/python deck/capture.py` (one real question, uses API quota).
3. `deck/.venv/Scripts/python deck/build_deck.py`
4. Open in PowerPoint and export to PDF.

## Screenshot (slide 3)
`shots/answer.png`, taken 28 Dec 2026 from the running app. Question: "Which talukas in
Jalgaon district are over-exploited?" Raver 135.34% and Yawal 109.48% match
`gw_assessment`, 2025, in `backend/data/sindhu.db`. "2 of 15" is from the app's reply.

## Numbers
| Slide | Figure | Source |
|---|---|---|
| 4 | Maharashtra 2023 to 2025 loaded | `gw_assessment` joined to `unit`: 353, 359, 359 rows, Maharashtra only |
| 1, 4 | Argo 2023 to 2026 | `argo_profile`: 1,112 (2023), 1,429 (2024), 1,629 (2025) and 2,199 (2026, to 30 Dec) profiles |
| 4, 7 | Sensor water levels, 2026, to 30 Dec, refreshed weekly (`ingest/update.py`) | `water_reading`: 1,616 sensors, 34 districts, from the CGWB and GSDA telemetry files on the National Water Data Portal |
| 7 | Two estimates and their tested misses | `python -m ingest.build_estimates`, output of 31 Dec 2026; methods in `backend/research/` |
| 5, 6 | Of 100 each: English 89, Hindi 88, Marathi 85 correct plans; 27 of 38 misses show the same words and figures; no missed refusal | `python -m app.features.planner.score --file tests/exam_questions.jsonl`, one run, 29 Dec, report in `backend/tests/exam_results/2026-12-29_gemini.txt`. "Same words" was compared after the run. Wording checked by a second AI, not by speakers |
| 6 | 20 of each 100 should be refused or asked back | 16 refuse and 4 clarify per language in `backend/training/golden_cases.py` |
| 5 | AquaRAG: 60 queries, 88.3% ran | AquaRAG PDF, Table I |
| 5 | SeaSense: faithfulness 0.667, 65% pass, hallucination 0.200 | SeaSense PDF, Table I. Its conclusion says faithfulness 0.96, which disagrees |
| 6 | 302, 41, 7, 8, 1 (359 talukas) | `SELECT category, COUNT(*) FROM gw_assessment WHERE assessment_year = 2024 GROUP BY category` |
| 6 | 7 of 356 changed; 2, 1, 4 | 2024 joined to 2025 on `unit_id` with equal `assessed_as`; 359 matched by id, 356 comparable |
| 6 | Temperature profile, 28.18 and 12.68 degC, 1,627 profiles, 50 floats | 2025 rows, averaged by the app's `ocean/queries.py` LEVELS and `ocean/charts.average_profile` |
| 7 | Google may use question text | `docs/02_TRD.md` section 5a and `core/llm.py` |

## Paper cells on slide 5
Checked with pdftotext against the three PDFs in `papers/`.
- "not stated": no check of the query before it runs was found (SeaSense, FloatChat).
- "not found": no count of correct answers on a stated question set (all three). AquaRAG's
  introduction mentions result correctness but reports executability only.

## Claims about the app
Checked in the code: `planner/decision.py` and `choices.py` (fixed options, code finds
places and dates), `answer/templates.py` (en, hi, mr), `ocean/service.py` (table, no
map), `frontend/package.json` (Plotly, no Leaflet). Voice input: `features/voice` (IndicConformer, laptop), one real
Hindi recording transcribed correctly, accuracy not measured. Marathi voice has not been run on real Marathi audio (`docs/14_VOICE.md`). Translation: `features/translate`
(IndicTrans2, beta). Bodhan speech to text: `kaggle/bodhan_stt.ipynb`, one run on 27 Dec, not
connected to the app. Read aloud is built but off, so the slides do not claim it.

## Still to fill
Repository or recording link (slide 7).

PS38 title: https://webathon.mhsscoe.acm.org/ (Track 05), read 27 Dec. Year of study: as given by Aaryan, all four in 2nd year.

## Logos and icons
Logos in `logos/`: Simple Icons 15.0.0 from `cdn.jsdelivr.net/npm/simple-icons@15.0.0/icons/`, downloaded
27 Dec, recoloured cream. The set is CC0; each logo remains its owner's trademark, and only tools
the project uses are shown. The Hugging Face mark stands for models fetched from there. Other icons
are characters of the Segoe MDL2 Assets font in Windows.

## Local planner (slides 4 and 7)
Qwen3-0.6B with a LoRA trained on Kaggle, second run 28 Dec. Scores and limits in `docs/16_LOCAL_PLANNER.md`. Off by default because it scores below the hosted model. No score is printed on a slide.

## Sindhu symbol (slide 1)
`logos/sindhu.png` is our own mark, a picture of `frontend/public/favicon.svg`. Not from the Simple Icons set.

Slide 6, "ours" (29 Dec): trained Qwen3-0.6B, hosted backup off, 81, 76, 69 of 100 and 5 of 48 missed refusals, report in `backend/tests/exam_results/2026-12-29_qwen.txt`. 23 and 36 of 45 are the first and second training rounds on `fresh_questions.jsonl` (docs/16). The line "No score is printed on a slide" above is from 28 Dec and no longer holds.
