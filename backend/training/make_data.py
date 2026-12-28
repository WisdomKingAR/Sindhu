"""Write training questions for the local planner. Run from backend/:

  python -m training.make_data            writes training/data/train.jsonl and val.jsonl

Labels come from the pattern a question was built from, so no model and no person
labelled them. Any question matching a test question is dropped.
"""

import json
import random
import re
import sqlite3
from pathlib import Path

from rapidfuzz import fuzz, process

from app.core.planner_prompt import answer_line, prompt
from app.features.planner import choices
from training.templates import FOLLOW_UPS, PATTERNS

BACKEND = Path(__file__).resolve().parents[1]
OUT = BACKEND / "training" / "data"
TEST_FILES = (
    "gold_questions.jsonl",
    "dev_questions.jsonl",
    "fresh_questions.jsonl",
    "exam_questions.jsonl",
)
NEAR_COPY = 92  # percent of characters shared with a test question
PER_PATTERN = 20  # fillings of each pattern
DEFAULTS = {
    "request": "data",
    "domain": "groundwater",
    "intent": "value",
    "metric": "not_said",
    "ocean_intent": "profile",
    "ocean_metric": "temp_c",
    "group_by": "district",
    "category": "none",
}
LEAD = {"en": ["please tell me", "I want to know", "hello,"], "hi": ["कृपया बताइए", "मुझे जानना है"],
        "mr": ["कृपया सांगा", "मला जाणून घ्यायचे आहे"], "hi_latin": ["batao", "please"],
        "mr_latin": ["sanga", "please"]}  # fmt: skip


def normal(text: str) -> str:
    return " ".join(re.sub(r"[?.!,।\"']", " ", text.casefold()).split())


def test_questions() -> list[str]:
    rows = []
    for name in TEST_FILES:
        with open(BACKEND / "tests" / name, encoding="utf-8-sig") as file:
            rows += [normal(json.loads(line)["q"]) for line in file if line.strip()]
    return rows


def place_names() -> dict[str, dict[str, list[str]]]:
    """District and taluka spellings, in Latin and in Devanagari."""
    names = {level: {"latin": [], "devanagari": []} for level in ("district", "unit")}
    with sqlite3.connect(BACKEND / "data" / "sindhu.db") as conn:
        for alias, level in conn.execute("SELECT alias, level FROM place_alias"):
            if level not in names or len(alias) < 3:
                continue
            script = "devanagari" if re.search(r"[\u0900-\u097F]", alias) else "latin"
            names[level][script].append(alias)
    for level in names.values():
        level["devanagari"] = level["devanagari"] or level["latin"]
    return names


def typo(text: str, rng: random.Random) -> str:
    """Drop or swap one letter of a Latin word."""
    spots = [m.start() for m in re.finditer(r"[a-z]{2}", text)]
    if not spots:
        return text
    i = rng.choice(spots)
    if rng.random() < 0.5:
        return text[:i] + text[i + 1 :]
    return text[:i] + text[i + 1] + text[i] + text[i + 2 :]


def fill(pattern: str, lang: str, names: dict, rng: random.Random) -> str:
    script = "devanagari" if lang in ("hi", "mr") else "latin"
    mixed = script == "devanagari" and rng.random() < 0.15  # a name typed in English
    pool = "latin" if mixed else script
    d, e = rng.sample(names["district"][pool], 2)
    text = pattern.format(
        d=d, e=e, u=rng.choice(names["unit"][pool]), y=rng.choice((2023, 2024, 2025))
    )
    if rng.random() < 0.2:
        text = f"{rng.choice(LEAD[lang])} {text}"
    if rng.random() < 0.12:
        text = typo(text, rng)
    if rng.random() < 0.3:
        text = text.lower()
    return text + ("?" if rng.random() < 0.5 else "")


def build(seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    names = place_names()
    held = test_questions()
    rows, seen = [], set()
    for blocks, continues in ((PATTERNS, False), (FOLLOW_UPS, True)):
        for labels, patterns in blocks:
            for lang, group in patterns.items():
                for pattern in group:
                    for _ in range(PER_PATTERN):
                        text = fill(pattern, lang, names, rng)
                        key = normal(text)
                        if key in seen or process.extractOne(
                            key, held, scorer=fuzz.ratio, score_cutoff=NEAR_COPY
                        ):
                            continue
                        seen.add(key)
                        picked = DEFAULTS | labels | {"language": lang[:2]}
                        rows.append(row(text, picked, continues, rng))
    rng.shuffle(rows)
    return rows


def row(text: str, picked: dict, continues: bool, rng: random.Random) -> dict:
    # A full question is also seen mid-conversation, where one more field is asked.
    follow_up = continues or rng.random() < 0.3
    questions = choices.questions(follow_up)
    if follow_up:
        picked = picked | {"follow_up": "continues" if continues else "alone"}
    return {
        "prompt": prompt(text, list(questions)),
        "answer": answer_line(questions, picked),
    }


def main() -> None:
    rows = build()
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {
        "choices": choices.CHOICES_VERSION,
        "options": {k: list(q["criteria"]) for k, q in choices.questions(True).items()},
    }
    (OUT / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    cut = len(rows) // 20
    for name, part in (("val", rows[:cut]), ("train", rows[cut:])):
        with open(OUT / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as file:
            file.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in part)
        print(f"{name}: {len(part)} questions")


if __name__ == "__main__":
    main()
