# Local planner (Qwen3-0.6B)

The planner's fixed choices can be answered by a small model on the laptop. It only picks
letters. It never writes a number, a place or a query. Gemini stays behind it.

Status on 28 Dec: code and training data ready. Not trained and not measured yet.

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
