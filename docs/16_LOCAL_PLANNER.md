# Local planner (Qwen3-0.6B)

The planner's fixed choices can be answered by a small model on the laptop. It only picks
letters. It never writes a number, a place or a query. Gemini stays behind it.

Status on 28 Dec: trained once and measured. It missed the gate, so Gemini stays the default.

## Turn it on
In `backend/.env`: `PLANNER=local`. It needs torch and transformers (same as translation)
and the model in `backend/models/`. Optional: `LOCAL_MODEL` (folder), `LOCAL_CONFIDENCE`
(default 0.6, below which Gemini is asked). A missing model or any error also uses Gemini.

## Train it
1. `python -m training.make_data` writes `training/data/` (train, val, meta).
2. Run `kaggle/qwen_planner.ipynb` on a Kaggle T4 with those three files.
3. Unzip `sindhu-planner.zip` into `backend/models/sindhu-planner`, set `LOCAL_MODEL` to it.

If the choices in `features/planner/choices.py` change, train again. An old model is refused.

## Training questions
Built from patterns in `training/templates.py`, about 3,900 in en, hi, mr and Romanised.
No Konkani. Questions close to any of the 145 test questions are dropped. Limits:
patterns are more regular than real questions, and they were written by someone who had
seen the test questions. Only the test files measure it.

## The gate
Default only if it matches Gemini on the gold questions (27/30 en, 26/30 hi, 27/30 mr)
and answers in under about 3 s on the laptop. Otherwise it stays behind the setting.

## Measured on 28 Dec (one run, hosted backup off)
| Gold questions | Local | Gemini |
|---|---|---|
| English | 20/30 | 27/30 |
| Hindi | 19/30 | 26/30 |
| Marathi | 17/30 | 27/30 |
| Romanised and mixed | 8/12 | 11/12 |

Model time per question on the laptop: median 1.97 s, slowest 2.33 s. The first question
took 34.7 s with loading. It never wrongly refused, but it answered 5 questions it should
have refused (nitrate levels, and why water is falling).

On 195 held-back template questions it got 99% of letters right, so the templates are too
narrow. Common misses: salinity read as temperature, "extracts the most" read as stage %,
depth profiles read as time series, semi-critical read as critical.

The gold misses have now been read. If the templates are changed to fix them, the gold
score is no longer a fair test, and new unseen questions are needed.

## Fresh questions (28 Dec)
`tests/fresh_questions.jsonl`, 45 questions, made by `python -m training.make_checks`. Code
chose the expected plan, Gemini only worded each question. No person has reviewed them.
The first run showed three mistakes in the expected plans (old district names, and
`group_by` on taluka counts) and a real bug: everyday words were read as district names.
All were fixed, then both were scored again.

| Fresh questions | Local, first model | Gemini |
|---|---|---|
| English | 11/15 | 14/15 |
| Hindi | 8/15 | 15/15 |
| Marathi | 4/15 | 15/15 |

Gemini's score is after fixes made with these questions in view, so it is on the high side.
Gemini also worded them, a small advantage.

## Second model (28 Dec, 10,055 training questions)
Kaggle run 52 minutes. Hosted backup off.

| Questions | First | Second | Gemini |
|---|---|---|---|
| Fresh, English | 11/15 | 12/15 | 14/15 |
| Fresh, Hindi | 8/15 | 13/15 | 15/15 |
| Fresh, Marathi | 4/15 | 11/15 | 15/15 |
| Gold, English | 20/30 | 23/30 | 27/30 |
| Gold, Hindi | 19/30 | 24/30 | 26/30 |
| Gold, Marathi | 17/30 | 23/30 | 27/30 |

Model time per question: median 2.22 s, slowest 3.01 s. It still misses the gate, so
Gemini stays the default. It still reads some "most water extracted" questions as stage %,
and answers some questions it should refuse (nitrate, train timings, why wells are dry).
The gold score is on the high side: the new patterns were written after reading its misses.
The fresh questions were not in the training data.

## The 300 question exam (29 Dec, one run each)
Second model, hosted backup off (`LOCAL_CONFIDENCE=0`). Reports are in `backend/tests/exam_results/`.
Set `LOCAL_MODEL` to the trained folder: without it the untrained Qwen3-0.6B is loaded, which scored
21, 20 and 20 of 100 on the same exam (`2026-12-29_qwen_untrained.txt`), which serves as the before training score.

| Exact plan, out of 100 | Qwen (trained) | Gemini |
|---|---|---|
| English | 81 (72 to 87%) | 89 (81 to 94%) |
| Hindi | 76 (67 to 83%) | 88 (80 to 93%) |
| Marathi | 69 (59 to 77%) | 85 (77 to 91%) |
| Same words shown as the expected plan, en / hi / mr | 91 / 86 / 76 | 98 / 97 / 94 |
| Answered something it should refuse (of 48) | 5 | 0 |

The exact plan score is the official one. "Same words" was worked out after seeing the results: it
ignores plan differences that leave the text unchanged (a chart may still differ). Many of them are
`group_by` on category counts, which the answer key should not have required. The key is not changed.
Qwen took about 1.8 s a question after loading. The wording has had no confirmed speaker check.

Two bugs seen in Gemini's misses were fixed afterwards: a water depth question in Hindi or Marathi
was refused, and a long Hindi or Marathi phrase for ocean floats was read as a district name. The
scores above are from before the fix, and the exam has now been used for a fix.
