"""Write a fresh set of test questions. Run from backend/:

  python -m training.make_checks      writes tests/fresh_questions.jsonl

Two steps, so the answer key never comes from a model. Code first picks what each
question is about (kind, language, style, places, year) and from that the expected plan.
Gemini then only words the question. It is shown neither the training patterns nor the
other test files. These are machine-worded questions, not ones real users asked.
"""

import itertools
import json
from pathlib import Path

from app.core import llm

OUT = Path(__file__).resolve().parents[1] / "tests" / "fresh_questions.jsonl"

LANGS = {"en": "English", "hi": "Hindi", "mr": "Marathi"}
STYLES = {
    "plain": "an ordinary full question",
    "casual": "short and casual, the way someone types on a phone",
    "polite": "a longer, polite request with a little background about the asker",
    "latin": "typed in Latin letters, not Devanagari, the way people chat",
    "mixed": "with one or two English words mixed into the sentence",
}
DISTRICTS = ("Ahilyanagar", "Solapur", "Wardha", "Dhule", "Satara", "Akola", "Jalna")
PAIRS = (
    ("Phaltan", "Satara"),
    ("Paithan", "Chhatrapati Sambhajinagar"),
    ("Baramati", "Pune"),
)


def _district(name: str) -> dict:
    return {"level": "district", "name": name, "state": "Maharashtra"}


def _unit(name: str, district: str) -> dict:
    return {"level": "unit", "name": name, "district": district, "state": "Maharashtra"}


STATE = {"level": "state", "name": "Maharashtra", "state": "Maharashtra"}


def _query(intent: str, **given: object) -> dict:
    empty = dict.fromkeys(
        ("metric", "places", "years", "basin", "group_by", "category")
    )
    return {"action": "query", "intent": intent} | empty | given


def _sea(intent: str, metric: str | None, year: int) -> dict:
    return _query(intent, metric=metric, years=[year], basin="Arabian Sea")


def _no(action: str = "refuse") -> dict:
    empty = dict.fromkeys(
        ("intent", "metric", "places", "years", "basin", "group_by", "category")
    )
    return {"action": action} | empty


def kinds(d: str, e: str, unit: tuple[str, str], year: int) -> list[tuple[str, dict]]:
    """(what to ask about, the expected plan)."""
    u = f"{unit[0]} taluka"
    return [
        (
            f"the stage (percentage) of groundwater extraction of {u} in {year}",
            _query("value", metric="stage_pct", places=[_unit(*unit)], years=[year]),
        ),
        (
            f"how much water recharged the ground in {d} district in {year}",
            _query("value", metric="recharge_ham", places=[_district(d)], years=[year]),
        ),
        (
            (
                f"comparing the total amount of groundwater drawn out in {d} district and "
                f"{e} district in {year}"
            ),
            _query(
                "compare",
                metric="extract_total_ham",
                places=[_district(d), _district(e)],
                years=[year],
            ),
        ),
        (
            (
                f"which talukas of {d} district drew out the largest amount of water in "
                f"{year}"
            ),
            _query(
                "rank",
                metric="extract_total_ham",
                places=[_district(d)],
                years=[year],
                group_by="unit",
            ),
        ),
        (
            (
                f"how many talukas of {d} district were in the semi-critical category in "
                f"{year}"
            ),
            _query(
                "category_count",
                places=[_district(d)],
                years=[year],
                category="semi_critical",
            ),
        ),
        (
            (
                f"how the use of groundwater in {d} district divides between farming, "
                f"homes and factories in {year}"
            ),
            _query(
                "sector_split",
                metric="extract_total_ham",
                places=[_district(d)],
                years=[year],
            ),
        ),
        (
            f"how salty the Arabian Sea is at different depths in {year}",
            _sea("profile", "psal", year),
        ),
        (
            (
                f"how the Arabian Sea's surface saltiness went up and down over the months "
                f"of {year}"
            ),
            _sea("timeseries", "psal", year),
        ),
        (
            f"how the temperature of the Arabian Sea surface changed during {year}",
            _sea("timeseries", "temp_c", year),
        ),
        (
            f"seeing on a map where the Argo floats were in the Arabian Sea in {year}",
            _sea("float_map", None, year),
        ),
        (f"the amount of a chemical in the drinking water of {d}", _no()),
        (f"the reason why wells are drying up in {d} district", _no()),
        (f"how much groundwater {d} district will have in the year 2032", _no()),
        ("the groundwater situation in a city in another Indian state", _no()),
        ("something that has nothing to do with water or the sea", _no()),
    ]


def plan_rows() -> list[dict]:
    """Every kind once in every language, with styles, places and years rotating."""
    styles = itertools.cycle(STYLES)
    rows = []
    for round_, lang in enumerate(LANGS):
        for n in range(len(kinds("", "", PAIRS[0], 2025))):
            d, e = DISTRICTS[(n + round_) % 7], DISTRICTS[(n + round_ + 3) % 7]
            about, expect = kinds(d, e, PAIRS[(n + round_) % 3], 2023 + (n % 3))[n]
            style = next(styles)
            if lang == "en" and style in ("latin", "mixed"):
                style = "casual"
            rows.append(
                {
                    "id": f"fresh-{lang}-{n + 1:02d}",
                    "lang": lang,
                    "about": about,
                    "style": style,
                    "expect": expect,
                }
            )
    return rows


def word(rows: list[dict]) -> dict[str, str]:
    """One question per row, from Gemini."""
    asked = "\n".join(
        f"{r['id']} | {LANGS[r['lang']]} | {STYLES[r['style']]} | about: {r['about']}"
        for r in rows
    )
    schema = {
        "type": "object",
        "properties": {r["id"]: {"type": "string"} for r in rows},
        "required": [r["id"] for r in rows],
    }
    system = (
        "You write test questions for a public data service about groundwater in "
        "Maharashtra and the Arabian Sea. For each line write one question a real "
        "person in Maharashtra might type, in the language and style given, asking "
        "for exactly what 'about' says. Keep every place name and year. Vary the "
        "wording from line to line. Do not translate the 'about' text word for word. "
        "Do not answer."
    )
    return json.loads(llm.generate_json(system, asked, schema))


def main() -> None:
    rows = plan_rows()
    text = word(rows)
    with open(OUT, "w", encoding="utf-8", newline="\n") as file:
        for r in rows:
            out = {"id": r["id"], "q": text[r["id"]].strip()}
            out |= {"lang": r["lang"], "expect": r["expect"]}
            file.write(json.dumps(out, ensure_ascii=False) + "\n")
    print(f"{OUT.name}: {len(rows)} questions")


if __name__ == "__main__":
    main()
