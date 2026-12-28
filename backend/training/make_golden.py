"""Write the 300 question exam from golden_cases.py. Run from backend/:

  python -m training.make_golden

Writes tests/exam_questions.jsonl (100 cases, each in English, Hindi and Marathi) and,
if it is not there yet, tests/exam_review.csv for speakers to mark. An existing review
sheet is never overwritten. It stops if a question is a near copy of a training line, a
prompt example or a question in another test file, or if a place or year is not held.

This set is for measuring only. Never train on it or tune the planner to its mistakes.
"""

import csv
import json
import re
import sys
from pathlib import Path

from rapidfuzz import fuzz, process

from app.features.planner.prompt import EXAMPLES
from training.golden_cases import CASES
from training.make_data import NEAR_COPY, normal

BACKEND = Path(__file__).resolve().parents[1]
OUT = BACKEND / "tests" / "exam_questions.jsonl"
SHEET = BACKEND / "tests" / "exam_review.csv"
TRAINING = (
    BACKEND / "training" / "data" / "train.jsonl",
    BACKEND / "training" / "data" / "val.jsonl",
)
OTHER_TESTS = ("gold_questions.jsonl", "dev_questions.jsonl", "fresh_questions.jsonl")
LANGS = ("en", "hi", "mr")


def rows() -> list[dict]:
    return [
        {"id": f"exam-{lang}-{n:03d}", "q": words[i], "lang": lang, "expect": plan}
        for i, lang in enumerate(LANGS)
        for n, (plan, *words) in enumerate(CASES, start=1)
    ]


def seen_before() -> list[str]:
    """Every question the model or its builder has already met."""
    seen = [normal(question) for question, _ in EXAMPLES]
    for name in OTHER_TESTS:
        with open(BACKEND / "tests" / name, encoding="utf-8-sig") as file:
            seen += [normal(json.loads(line)["q"]) for line in file if line.strip()]
    for path in TRAINING:
        if not path.exists():
            print(f"not checked against {path.name}: the file is not here")
            continue
        with open(path, encoding="utf-8") as file:
            for line in file:
                prompt = json.loads(line)["prompt"]
                found = re.match(r"Sort: (.*)\nFields:", prompt, re.DOTALL)
                if not found:
                    sys.exit(f"{path.name} has a line in a form this check cannot read")
                seen.append(normal(found[1]))
    return seen


def near_copies(made: list[dict], seen: list[str]) -> list[str]:
    bad = []
    for row in made:
        hit = process.extractOne(
            normal(row["q"]), seen, scorer=fuzz.ratio, score_cutoff=NEAR_COPY
        )
        if hit:
            bad.append(f"{row['id']} ({hit[1]:.0f}%): {row['q']}  ~  {hit[0]}")
    return bad


def expected_words(plan: dict) -> str:
    """The answer key in plain words, for the person marking the sheet."""
    if plan["action"] == "refuse":
        return "should be refused"
    if plan["action"] == "clarify":
        return "should ask which place or what is meant"
    parts = [plan["intent"], plan["metric"], plan["category"]]
    parts += [p["name"] for p in plan["places"] or []]
    parts += [str(y) for y in plan["years"] or []]
    if plan["group_by"]:
        parts.append(f"by {plan['group_by']}")
    return ", ".join(p for p in parts if p).replace("_", " ")


def write_sheet() -> None:
    head = ["case", "expected", "english", "hindi", "marathi"]
    head += ["hindi ok (y/n)", "hindi better wording"]
    head += ["marathi ok (y/n)", "marathi better wording"]
    with open(SHEET, "w", encoding="utf-8-sig", newline="") as file:  # opens in Excel
        sheet = csv.writer(file)
        sheet.writerow(head)
        for n, (plan, *words) in enumerate(CASES, start=1):
            sheet.writerow([n, expected_words(plan), *words, "", "", "", ""])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    made = rows()
    if len({normal(r["q"]) for r in made}) != len(made):
        sys.exit("Two exam questions are the same")
    if bad := near_copies(made, seen_before()):
        sys.exit("Near copies of questions already seen:\n" + "\n".join(bad))
    with open(OUT, "w", encoding="utf-8", newline="\n") as file:
        file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in made)
    print(f"{OUT.name}: {len(made)} questions")
    if SHEET.exists():
        print(f"{SHEET.name}: kept as it is, so no marks are lost")
    else:
        write_sheet()
        print(f"{SHEET.name}: {len(CASES)} rows")


if __name__ == "__main__":
    main()
