import pytest
from pydantic import ValidationError

from app.core.schema import ChatRequest, ChatResponse, QueryPlan

PLAN = {
    "action": "query",
    "language": "en",
    "domain": "groundwater",
    "intent": "trend",
    "metric": "stage_pct",
    "places": [{"level": "district", "name": "Nashik", "state": "Maharashtra"}],
    "basin": None,
    "years": [2024, 2025],
    "date_from": None,
    "date_to": None,
    "category": None,
    "group_by": None,
    "limit": 20,
    "lowest_first": False,
    "depth_dbar": None,
    "message": None,
}
SESSION = "6f1c1f0e-6f0a-4c69-9a3e-0f6f5f0f7a11"


def test_the_plan_in_the_docs_is_valid() -> None:
    assert QueryPlan.model_validate(PLAN).model_dump(mode="json") == {
        **PLAN,
        "places": [{**PLAN["places"][0], "district": None}],
    }


@pytest.mark.parametrize(
    "change",
    [
        {"sql": "DROP TABLE unit"},
        {"intent": "forecast"},
        {"metric": "rainfall"},
        {"action": "delete"},
        {"limit": 101},
        {"limit": 0},
        {"intent": None},
        {"metric": None},
        {"domain": None},
        {"metric": "psal"},  # an ocean metric on a groundwater plan
        {"intent": "rank"},  # a rank must say what it lists
        {"date_from": "last June"},
    ],
)
def test_bad_plans_are_rejected(change: dict) -> None:
    with pytest.raises(ValidationError):
        QueryPlan.model_validate({**PLAN, **change})


def test_refusal_needs_no_other_field() -> None:
    assert QueryPlan(action="refuse", language="mr").places == []


@pytest.mark.parametrize(
    "change",
    [
        {"message": ""},
        {"message": "   "},
        {"message": "x" * 501},
        {"message": "x" * 10_000},
        {"session_id": "not-a-uuid"},
        {"language": "ta"},
        {"admin": True},
    ],
)
def test_bad_requests_are_rejected(change: dict) -> None:
    good = {"session_id": SESSION, "message": "Hello", "language": "auto"}
    ChatRequest.model_validate(good)
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({**good, **change})


def test_response_links_must_be_https() -> None:
    source = {
        "title": "Report",
        "url": "javascript:alert(1)",
        "period": "2024 assessment",
        "retrieved_on": "2026-12-27",
    }
    with pytest.raises(ValidationError):
        ChatResponse(type="answer", language="en", text="x", sources=[source])
    source["url"] = "https://example.org/report.pdf"
    response = ChatResponse(type="answer", language="en", text="x", sources=[source])
    assert response.chart is None
    assert response.warnings == []
