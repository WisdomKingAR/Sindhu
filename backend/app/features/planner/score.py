"""Score the planner on a question file.

Run from backend/:
  python -m app.features.planner.score                 the held-out test
  python -m app.features.planner.score --file tests/dev_questions.jsonl
  python -m app.features.planner.score --check         check the file, no model call

A plan is compared after its places are matched to the database. Every field must be
equal; there are no half marks. The expected figures ("value") are not checked here,
because that needs the database queries.
"""

import argparse
import json
import math
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings, get_settings
from app.core.llm import LLMError
from app.core.schema import Action, GroupBy, Intent, Metric, Place, QueryPlan
from app.features.places.matcher import PlaceIndex
from app.features.places.queries import load_aliases
from app.features.planner.choices import CHOICES_VERSION
from app.features.planner.planner import Generate, make_plan
from app.features.planner.prompt import EXAMPLES, PROMPT_VERSION

GOLD_FILE = Path(__file__).resolve().parents[3] / "tests" / "gold_questions.jsonl"
FIELDS = ("intent", "metric", "group_by", "category", "places", "years", "basin")


class Expect(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Action
    intent: Intent | None = None
    metric: Metric | None = None
    group_by: GroupBy | None = None
    category: str | None = None
    places: list[Place] | None = None
    years: list[int] | None = None
    basin: str | None = None


class Row(BaseModel):
    id: str | int
    q: str
    lang: str
    expect: Expect


@dataclass(frozen=True)
class Result:
    row: Row
    plan: QueryPlan | None  # None: the model could not be reached
    wrong: list[str]

    @property
    def correct(self) -> bool:
        return self.plan is not None and not self.wrong


def load_rows(path: Path) -> list[Row]:
    """Read the file. An error names the line and field but never shows the row."""
    rows = []
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            rows.append(Row.model_validate_json(line))
        except ValidationError as error:
            fields = {".".join(str(p) for p in e["loc"]) for e in error.errors()}
            raise ValueError(
                f"{path.name} line {number}: check {', '.join(sorted(fields)) or 'JSON'}"
            ) from None
    return rows


def _comparable(field: str, value: object) -> object:
    """One form for values that mean the same: [] and null, order, Arabian_Sea."""
    if not value:
        return None
    if field == "places":
        return sorted(
            (p.level, p.name, p.state or "", p.district or "")
            if p.level == "unit"
            else (p.level, p.name, p.state or "", "")
            for p in value
        )
    if field == "years":
        return sorted(set(value))
    if field in ("basin", "category"):
        return re.sub(r"[-_ ]+", " ", str(value)).casefold()
    return value


def mismatches(expect: Expect, plan: QueryPlan) -> list[str]:
    """Names of the fields that differ. Empty means correct."""
    if expect.action != plan.action:
        return ["action"]
    if expect.action != "query":
        return []
    return [
        field
        for field in FIELDS
        if _comparable(field, getattr(expect, field))
        != _comparable(field, getattr(plan, field))
    ]


def group_of(row: Row) -> str:
    """Language, with Romanised and mixed-script rows on their own line (docs/12)."""
    if row.lang not in ("hi", "mr"):
        return row.lang
    if not re.search(r"[\u0900-\u097F]", row.q):
        return f"{row.lang} romanised"
    if re.search(r"[A-Za-z]{2,}", row.q):
        return f"{row.lang} mixed"
    return row.lang


def likely_range(right: int, total: int) -> tuple[int, int]:
    """95% range (Wilson) for the true share, in whole percent."""
    z = 1.96
    share = right / total
    base = 1 + z * z / total
    middle = (share + z * z / (2 * total)) / base
    half = z / base * math.sqrt(share * (1 - share) / total + z * z / (4 * total**2))
    return round(100 * (middle - half)), round(100 * (middle + half))


def score_rows(
    rows: list[Row],
    index: PlaceIndex,
    generate: Generate | None = None,
    delay: float = 0,
) -> list[Result]:
    results = []
    started = time.monotonic()
    for number, row in enumerate(rows):
        if number:  # a counter on stderr, so the report on stdout stays clean
            each = (time.monotonic() - started) / number
            left = each * (len(rows) - number) / 60
            print(
                f"{number} of {len(rows)} done, {each:.1f} s each, "
                f"about {left:.0f} min left",
                file=sys.stderr,
                flush=True,
            )
        if number and delay:
            time.sleep(delay)
        try:
            plan = make_plan(row.q, index, generate=generate).plan
        except LLMError:
            results.append(Result(row, None, ["no reply"]))
            continue
        results.append(Result(row, plan, mismatches(row.expect, plan)))
    return results


def _count_line(label: str, results: list[Result]) -> str:
    ids = ", ".join(str(r.row.id) for r in results)
    return f"{label}: {len(results)}" + (f" [{ids}]" if ids else "")


def report(results: list[Result], version: str = PROMPT_VERSION) -> str:
    lines = [f"Prompt {version}. Correct plans, after place matching:"]
    totals = Counter(group_of(r.row) for r in results)
    right = Counter(group_of(r.row) for r in results if r.correct)
    lines += [f"  {g}: {right[g]}/{totals[g]}" for g in sorted(totals)]

    lines += ["", "By language, all scripts, with the likely range (95%):"]
    for lang in sorted({r.row.lang for r in results}):
        of_lang = [r for r in results if r.row.lang == lang]
        good = sum(r.correct for r in of_lang)
        low, high = likely_range(good, len(of_lang))
        lines.append(f"  {lang}: {good}/{len(of_lang)} ({low} to {high}%)")

    answered = [r for r in results if r.plan]

    def pairs(expected: set[str], got: set[str]) -> list[Result]:
        return [
            r
            for r in answered
            if r.row.expect.action in expected and r.plan.action in got
        ]

    lines += [
        "",
        _count_line(
            "Wrong refusals (answerable, but refused)", pairs({"query"}, {"refuse"})
        ),
        _count_line(
            "Wrong questions back (answerable, but asked to clarify)",
            pairs({"query"}, {"clarify"}),
        ),
        _count_line(
            "Missed refusals (should be refused, but answered)",
            pairs({"refuse"}, {"query"}),
        ),
        _count_line(
            "Missed clarifications (should ask, but answered)",
            pairs({"clarify"}, {"query"}),
        ),
        _count_line(
            "Refused and asked mixed up",
            pairs({"refuse"}, {"clarify"}) + pairs({"clarify"}, {"refuse"}),
        ),
        _count_line("No reply from the model", [r for r in results if r.plan is None]),
    ]
    for r in results:
        if r.correct:
            continue
        lines += ["", f"FAIL {r.row.id} ({group_of(r.row)}): {', '.join(r.wrong)}"]
        lines.append(f"  question: {r.row.q}")
        if r.plan is None:
            continue
        for field in r.wrong:
            for label, source in (("expected", r.row.expect), ("got", r.plan)):
                value = getattr(source, field)
                if field == "places":
                    value = [p.model_dump(exclude_none=True) for p in value or []]
                lines.append(
                    f"  {field} {label}: {json.dumps(value, ensure_ascii=False)}"
                )
    return "\n".join(lines)


def in_prompt(rows: list[Row]) -> list[str]:
    """Rows whose question is also a prompt example. They would not be a fair test."""
    examples = {question.casefold() for question, _ in EXAMPLES}
    return [str(row.id) for row in rows if row.q.strip().casefold() in examples]


def load_index(database_url: str) -> PlaceIndex:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return PlaceIndex(load_aliases(connection))
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--file", type=Path, default=GOLD_FILE)
    parser.add_argument("--check", action="store_true", help="check the file only")
    parser.add_argument(
        "--delay", type=float, default=0, help="seconds between questions"
    )
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

    try:
        rows = load_rows(args.file)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    if copied := in_prompt(rows):
        sys.exit(f"These rows are also prompt examples: {', '.join(copied)}")
    if args.check:
        counts = Counter(group_of(row) for row in rows)
        print(f"{len(rows)} rows are well formed: {dict(sorted(counts.items()))}")
        return

    try:
        settings: Settings = get_settings()
    except ValidationError:
        sys.exit("Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env first.")
    try:
        index = load_index(settings.database_url)
    except SQLAlchemyError:
        sys.exit("No database. Run from backend/: python -m ingest.ingest_assessments")
    model, version = settings.gemini_model, PROMPT_VERSION
    if settings.planner == "decision":
        model, version = settings.gemini_decision_model, CHOICES_VERSION
    if settings.planner == "local":
        model, version = settings.local_model, CHOICES_VERSION
    print(f"Planner {settings.planner}, model {model}, file {args.file.name}")
    print(report(score_rows(rows, index, delay=args.delay), version))


if __name__ == "__main__":
    main()
