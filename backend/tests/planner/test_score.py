"""The scorer, on rows made up here. The gold file is never read by a test."""

import json
from pathlib import Path

import pytest

from app.core.llm import LLMError
from app.core.schema import QueryPlan
from app.features.places.matcher import PlaceIndex
from app.features.planner.prompt import EXAMPLES
from app.features.planner.score import (
    Row,
    group_of,
    in_prompt,
    load_rows,
    mismatches,
    report,
    score_rows,
)

DEV_FILE = Path(__file__).parents[1] / "dev_questions.jsonl"
EXPECT = {
    "action": "query",
    "intent": "value",
    "metric": "stage_pct",
    "places": [{"level": "district", "name": "Pune", "state": "Maharashtra"}],
}


def row(q: str = "q", lang: str = "en", **expect: object) -> Row:
    return Row(id=q, q=q, lang=lang, expect={**EXPECT, **expect})


def plan(**change: object) -> QueryPlan:
    base = {"language": "en", "domain": "groundwater", **EXPECT}
    return QueryPlan.model_validate({**base, **change})


def test_same_plan_is_correct() -> None:
    assert mismatches(row().expect, plan()) == []


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"intent": "compare"}, "intent"),
        ({"metric": "extract_total_ham"}, "metric"),
        ({"years": [2024]}, "years"),
        ({"category": "critical"}, "category"),
        ({"group_by": "unit"}, "group_by"),
        ({"places": []}, "places"),
        ({"action": "clarify"}, "action"),
    ],
)
def test_one_wrong_field_is_a_miss(change: dict, field: str) -> None:
    assert mismatches(row().expect, plan(**change)) == [field]


def test_empty_list_equals_null() -> None:
    assert mismatches(row(places=[], years=[]).expect, plan(places=[])) == []


def test_order_of_places_and_years_does_not_matter() -> None:
    pune = EXPECT["places"][0]
    thane = {**pune, "name": "Thane"}
    expect = row(places=[pune, thane], years=[2025, 2024]).expect
    assert mismatches(expect, plan(places=[thane, pune], years=[2024, 2025])) == []


def test_unit_district_is_compared() -> None:
    raigad = {
        "level": "unit",
        "name": "Karjat",
        "state": "Maharashtra",
        "district": "Raigad",
    }
    other = {**raigad, "district": "Ahilyanagar"}
    assert mismatches(row(places=[raigad]).expect, plan(places=[raigad])) == []
    assert mismatches(row(places=[raigad]).expect, plan(places=[other])) == ["places"]


def test_refuse_rows_score_the_action_only() -> None:
    expect = row(action="refuse", intent="trend").expect
    assert mismatches(expect, QueryPlan(action="refuse", language="en")) == []
    assert mismatches(expect, plan()) == ["action"]


def test_groups_keep_mixed_typing_apart() -> None:
    assert group_of(row("पुणे सुरक्षित आहे का?", "mr")) == "mr"
    assert group_of(row("Pune safe aahe ka?", "mr")) == "mr romanised"
    assert group_of(row("पुणे ची stage of extraction किती?", "mr")) == "mr mixed"
    assert group_of(row("Is Pune safe?", "en")) == "en"


def test_scores_after_place_matching_and_reports_refusals(index: PlaceIndex) -> None:
    replies = {
        "right": {"places": [{"level": "district", "name": "Poona"}]},
        "wrong refusal": {"action": "refuse"},
        "missed refusal": {},
        "outage": None,
    }

    def fake(system: str, prompt: str, schema: dict) -> str:
        change = replies[json.loads(prompt)["question"]]
        if change is None:
            raise LLMError("RateLimitError")
        return json.dumps({"language": "en", "domain": "groundwater"} | EXPECT | change)

    rows = [
        row("right"),
        row("wrong refusal"),
        row("missed refusal", action="refuse"),
        row("outage"),
    ]
    text = report(score_rows(rows, index, generate=fake))
    assert "en: 1/4" in text
    assert "Wrong refusals (answerable, but refused): 1 [wrong refusal]" in text
    assert "should be refused, but answered): 1 [missed refusal]" in text
    assert "No reply from the model: 1 [outage]" in text


def test_a_bad_row_is_named_without_showing_it(tmp_path: Path) -> None:
    path = tmp_path / "rows.jsonl"
    path.write_text(
        '{"id": "7", "q": "secret words", "lang": "en", "expect": {"action": "x"}}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="line 1") as caught:
        load_rows(path)
    assert "secret words" not in str(caught.value)


def test_dev_file_is_well_formed(index: PlaceIndex) -> None:
    rows = load_rows(DEV_FILE)
    assert len({r.id for r in rows}) == len(rows)
    # A model that answers perfectly must get full marks on our own file.
    answers = {
        r.q: {"language": "en", "domain": "groundwater"}
        | r.expect.model_dump(mode="json", exclude_unset=True)
        for r in rows
    }
    for answer in answers.values():
        if answer.get("basin"):
            answer["domain"] = "ocean"

    def perfect(system: str, prompt: str, schema: dict) -> str:
        return json.dumps(answers[json.loads(prompt)["question"]])

    results = score_rows(rows, index, generate=perfect)
    assert [r.row.id for r in results if not r.correct] == []


def test_a_question_copied_into_the_prompt_is_caught() -> None:
    copied = row(EXAMPLES[0][0].upper())
    assert in_prompt([copied, row("something else")]) == [copied.id]
