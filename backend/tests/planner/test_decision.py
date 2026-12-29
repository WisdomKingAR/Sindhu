"""The decision planner with made-up choices. These test our code, not the model."""

import datetime
from pathlib import Path

import pytest
from fakes import FakeDecide
from fastapi.testclient import TestClient

from app.core import db
from app.core.config import Settings
from app.core.llm import LLMError
from app.core.schema import QueryPlan
from app.features.chat import route
from app.features.places.matcher import PlaceIndex
from app.features.planner import choices, messages, planner, words
from app.features.planner.planner import PlanResult, make_plan
from app.main import app
from ingest import ingest_assessments


def plan(
    index: PlaceIndex,
    question: str,
    language: str = "auto",
    previous: QueryPlan | None = None,
    **picks: object,
) -> PlanResult:
    return make_plan(question, index, language, previous, decide=FakeDecide(**picks))


def names(result: PlanResult) -> list[str]:
    return [p.name for p in result.plan.places]


def test_a_plain_question(index: PlaceIndex) -> None:
    fake = FakeDecide()
    got = make_plan("Is Nasik district safe in 2024?", index, decide=fake).plan
    assert (got.action, got.intent, got.metric) == ("query", "value", "stage_pct")
    assert got.places[0].name == "Nashik"
    assert got.years == [2024]
    assert (got.category, got.group_by, got.basin) == (None, None, None)
    assert len(fake.calls) == 1  # one request for every choice
    assert fake.calls[0][0] == "Is Nasik district safe in 2024?"


@pytest.mark.parametrize("reason", sorted(messages.REASONS))
@pytest.mark.parametrize("language", ["en", "hi", "mr"])
def test_a_refusal_is_a_fixed_sentence(
    index: PlaceIndex, reason: str, language: str
) -> None:
    result = plan(index, "q", request=reason, language=language)
    assert result.plan.action == "refuse"
    assert result.plan.message == messages.REASONS[reason][language]
    assert len(result.suggestions) == 3


def test_every_refusal_option_has_a_sentence() -> None:
    options = set(choices.questions(False)["request"]["criteria"])
    assert options - {"data", "missing"} == set(messages.REASONS)


def test_refusal_reasons_are_added_up(index: PlaceIndex) -> None:
    split = {"data": 0.4, "forecast": 0.35, "cause": 0.25}
    result = plan(index, "Pune", request=split)
    assert result.plan.message == messages.REASONS["forecast"]["en"]


@pytest.mark.parametrize(
    "picks",
    [
        {"request": {"data": 0.4, "missing": 0.3, "cause": 0.3}},
        {"domain": {"groundwater": 0.4, "ocean": 0.35, "both": 0.25}},
        {"intent": {"value": 0.3, "rank": 0.3, "coverage": 0.2, "sector_split": 0.2}},
        {"metric": {"stage_pct": 0.35, "recharge_ham": 0.35, "extractable_ham": 0.3}},
    ],
)
def test_doubt_means_asking(index: PlaceIndex, picks: dict) -> None:
    result = plan(index, "Pune", **picks)
    assert result.plan.action == "clarify"
    assert result.plan.message


@pytest.mark.parametrize(
    ("question", "status"),
    [
        ("Groundwater in Kerala", "refuse"),
        ("Compare Pune and Goa", "refuse"),
        ("Pune in 2019", "refuse"),
        ("Pune in 2027", "refuse"),
        ("What is the stage?", "clarify"),
        ("Is Karjat taluka safe?", "clarify"),
        ("Is Foobar taluka safe?", "clarify"),
    ],
)
def test_what_code_stops(index: PlaceIndex, question: str, status: str) -> None:
    assert plan(index, question).plan.action == status


def test_a_named_place_is_never_called_missing(index: PlaceIndex) -> None:
    result = plan(index, "Is Karjat taluka safe?", request="missing")
    assert result.suggestions == [
        "Karjat taluka, Ahilyanagar district",
        "Karjat taluka, Raigad district",
    ]


def test_an_unknown_name_is_repeated_back(index: PlaceIndex) -> None:
    assert "Foobar" in plan(index, "Is Foobar taluka safe?").plan.message


def test_the_model_can_say_a_city_is_outside(index: PlaceIndex) -> None:
    assert plan(index, "jaipur ka pani", request="outside").plan.action == "refuse"
    # A place we do hold needs more than a weak doubt from the model.
    doubt = {"outside": 0.6, "data": 0.4}
    assert plan(index, "Is Hingoli safe?", request=doubt).plan.action == "query"


def test_several_places_become_a_comparison(index: PlaceIndex) -> None:
    result = plan(index, "Pune or Satara, which is higher?", intent="rank")
    assert result.plan.intent == "compare"
    assert names(result) == ["Pune", "Satara"]
    split = {"value": 0.35, "compare": 0.35, "rank": 0.3}
    assert plan(index, "Pune, Satara", intent=split).plan.intent == "compare"


def test_a_comparison_with_one_known_place_asks(index: PlaceIndex) -> None:
    result = plan(index, "Compare Pune with Xyzabad", intent="compare")
    assert result.plan.action == "clarify"


def test_several_years_of_one_place_are_a_trend(index: PlaceIndex) -> None:
    got = plan(index, "Pune in 2023 and 2025", intent="compare").plan
    assert (got.intent, got.years) == ("trend", [2023, 2025])


@pytest.mark.parametrize(
    ("question", "years"),
    [
        ("Pune trend", [2023, 2024, 2025]),
        ("Pune from 2023 to 2025", [2023, 2024, 2025]),
        ("Pune since 2024", [2024, 2025]),
    ],
)
def test_trend_years(index: PlaceIndex, question: str, years: list[int]) -> None:
    assert plan(index, question, intent="trend").plan.years == years


@pytest.mark.parametrize(
    ("question", "years"),
    [
        ("Which talukas changed category?", [2024, 2025]),
        ("Which talukas changed category since 2023?", [2023, 2025]),
        ("category change 2023, 2024 and 2025", [2023, 2025]),
    ],
)
def test_category_change(index: PlaceIndex, question: str, years: list[int]) -> None:
    got = plan(index, question, intent="category_change").plan
    assert (got.years, got.group_by, got.metric) == (years, "unit", None)
    assert got.places[0].level == "state"


def test_rank_inside_a_district_lists_talukas(index: PlaceIndex) -> None:
    question = "Top 5 talukas of Latur by recharge"
    got = plan(index, question, intent="rank", metric="recharge_ham").plan
    assert got.places[0].level == "district"
    assert (got.group_by, got.limit, got.metric) == ("unit", 5, "recharge_ham")


def test_rank_of_districts_is_over_the_state(index: PlaceIndex) -> None:
    got = plan(index, "Which districts use most water?", intent="rank").plan
    assert got.group_by == "district"
    assert [p.level for p in got.places] == ["state"]


def test_list_in_a_category_uses_stage(index: PlaceIndex) -> None:
    picks = {"intent": "rank", "category": "critical", "metric": "not_said"}
    got = plan(index, "Which talukas in Satara are critical?", **picks).plan
    assert (got.category, got.metric, got.group_by) == ("critical", "stage_pct", "unit")


def test_count_of_talukas_and_districts(index: PlaceIndex) -> None:
    picks = {"intent": "category_count", "category": "safe"}
    got = plan(index, "How many talukas are safe?", **picks).plan
    assert (got.group_by, got.metric, got.category) == (None, None, "safe")
    assert got.places[0].level == "state"
    got = plan(index, "How many districts are safe?", **picks).plan
    assert got.group_by == "district"


def test_category_is_dropped_when_it_only_describes(index: PlaceIndex) -> None:
    assert plan(index, "Is Pune critical?", category="critical").plan.category is None


def test_ocean_month(index: PlaceIndex) -> None:
    picks = {"domain": "ocean", "ocean_metric": "psal"}
    got = plan(index, "Salinity by depth in June 2024 near Ratnagiri", **picks).plan
    assert (got.domain, got.intent, got.metric) == ("ocean", "profile", "psal")
    assert (got.basin, got.years) == ("Arabian Sea", [2024])
    # Kept only so the answer can say it covers the whole sea.
    assert [p.name for p in got.places] == ["Ratnagiri"]
    assert got.date_from == datetime.date(2024, 6, 1)
    assert got.date_to == datetime.date(2024, 6, 30)


def test_ocean_float_map_has_no_metric(index: PlaceIndex) -> None:
    picks = {"domain": "ocean", "ocean_intent": "float_map"}
    got = plan(index, "Where are the floats?", **picks).plan
    assert (got.intent, got.metric, got.years) == ("float_map", None, None)


@pytest.mark.parametrize(
    "question",
    ["Temperature in the Bay of Bengal", "बंगाल की खाड़ी", "Arabian Sea in 2015"],
)
def test_other_seas_and_years_are_refused(index: PlaceIndex, question: str) -> None:
    assert plan(index, question, domain="ocean").plan.action == "refuse"


def test_groundwater_and_ocean_together(index: PlaceIndex) -> None:
    got = plan(index, "Pune groundwater and sea temperature", domain="both").plan
    assert (got.domain, got.intent) == ("groundwater", "side_by_side")
    assert got.basin == "Arabian Sea"


def test_language(index: PlaceIndex) -> None:
    assert plan(index, "पुणे", language="mr").plan.language == "mr"
    fake = FakeDecide(language="mr")
    assert make_plan("पुणे", index, decide=fake).plan.language == "mr"
    assert make_plan("પુણે", index, decide=FakeDecide()).plan.language == "gu"


BEFORE = QueryPlan.model_validate(
    {
        "action": "query",
        "language": "en",
        "domain": "groundwater",
        "intent": "value",
        "metric": "recharge_ham",
        "places": [{"level": "district", "name": "Pune", "state": "Maharashtra"}],
        "years": [2024],
    }
)


def test_follow_up_question_is_only_asked_with_a_previous_plan(
    index: PlaceIndex,
) -> None:
    alone, later = FakeDecide(), FakeDecide()
    make_plan("Pune", index, decide=alone)
    make_plan("Pune", index, previous=BEFORE, decide=later)
    assert "follow_up" not in alone.calls[0][1]
    assert "follow_up" in later.calls[0][1]


@pytest.mark.parametrize(
    ("question", "picks", "place", "years", "metric"),
    [
        ("and in 2023?", {"request": "missing"}, "Pune", [2023], "recharge_ham"),
        ("what about Dhule?", {}, "Dhule", [2024], "recharge_ham"),
        ("and stage?", {"metric": "stage_pct"}, "Pune", [2024], "stage_pct"),
    ],
)
def test_follow_ups_change_one_thing(
    index: PlaceIndex, question: str, picks: dict, place: str, years: list, metric: str
) -> None:
    picks = {"follow_up": "continues"} | picks
    got = plan(index, question, previous=BEFORE, **picks).plan
    assert (got.action, got.intent) == ("query", "value")
    assert (got.places[0].name, got.years, got.metric) == (place, years, metric)
    assert BEFORE.years == [2024]  # the stored plan is not changed


def test_a_new_question_ignores_the_previous_plan(index: PlaceIndex) -> None:
    got = plan(index, "Is Dhule safe?", previous=BEFORE).plan
    assert (got.years, got.metric) == (None, "stage_pct")


def test_an_empty_follow_up_asks(index: PlaceIndex) -> None:
    picks = {"follow_up": "continues", "request": "missing"}
    assert plan(index, "and?", previous=BEFORE, **picks).plan.action == "clarify"


def test_outage_is_not_hidden(index: PlaceIndex) -> None:
    def down(text: str, questions: dict) -> dict:
        raise LLMError("RateLimitError")

    with pytest.raises(LLMError):
        make_plan("Pune", index, decide=down)


@pytest.mark.parametrize("name", ["decision", "generate"])
def test_the_setting_picks_the_planner(
    index: PlaceIndex, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    def used(label: str):
        def call(*_: object) -> None:
            raise LLMError(label)

        return call

    settings = Settings(
        _env_file=None, gemini_api_key="x", gemini_model="m", planner=name
    )
    monkeypatch.setattr(planner, "get_settings", lambda: settings)
    monkeypatch.setattr(planner.llm, "decide", used("decision"))
    monkeypatch.setattr(planner.llm, "generate_json", used("generate"))
    with pytest.raises(LLMError, match=name):
        make_plan("Pune", index)


def test_questions_fit_the_api_limits() -> None:
    for name, question in choices.questions(True).items():
        assert 2 <= len(question["criteria"]) <= 255
        assert name.replace("_", "").isalnum()
        assert question["type"] == "choice"
        assert question["instructions"]


def test_chat_uses_the_decision_planner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """From the HTTP request to an answer, with only the model replaced."""
    path = tmp_path / "test.db"
    ingest_assessments.load(path)
    engine = db.make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    settings = Settings(_env_file=None, gemini_api_key="x", gemini_model="m")
    fake = FakeDecide()
    monkeypatch.setattr(route, "get_settings", lambda: settings)
    monkeypatch.setattr(route.llm, "decide", fake)
    monkeypatch.setitem(app.dependency_overrides, db.get_engine, lambda: engine)
    route.reset_state()
    body = {
        "session_id": "3f0c8a52-3b6e-4a7e-9a57-0d1f6c2b9e11",
        "message": "Is Satara district safe in 2024?",
    }
    reply = TestClient(app).post("/api/chat", json=body)
    engine.dispose()
    assert reply.status_code == 200
    assert reply.json()["type"] == "answer"
    assert "Satara" in reply.json()["text"]
    assert len(fake.calls) == 1


# Follow-ups about the sea


def sea(index: PlaceIndex, question: str, previous: QueryPlan | None = None, **picks):
    picks = {"domain": "ocean", "follow_up": "continues"} | picks
    return plan(index, question, previous=previous, **picks)


def test_june_2024_then_and_in_july(index: PlaceIndex) -> None:
    first = sea(index, "Temperature by depth in June 2024").plan
    then = sea(index, "and in July?", first).plan
    assert then.date_from == datetime.date(2024, 7, 1)
    assert then.metric == "temp_c"


def test_february_2024_then_and_in_2023(index: PlaceIndex) -> None:
    first = sea(index, "Temperature by depth in February 2024").plan
    then = sea(index, "and in 2023?", first).plan
    assert then.date_from == datetime.date(2023, 2, 1)
    assert then.date_to == datetime.date(2023, 2, 28)


@pytest.mark.parametrize(
    "question", ["and salinity?", "and salinity in July?", "लवणता?"]
)
def test_temperature_then_and_salinity(index: PlaceIndex, question: str) -> None:
    first = sea(index, "Temperature by depth in June 2024").plan
    # The model has no "not said" option here, so its pick must not decide.
    assert sea(index, question, first, ocean_metric="temp_c").plan.metric == "psal"


def test_a_sea_follow_up_that_names_nothing_asks(index: PlaceIndex) -> None:
    first = sea(index, "Temperature by depth in June 2024").plan
    result = sea(index, "and there?", first, ocean_metric="psal")
    assert result.plan.action == "clarify"
    assert result.pending == first


def test_temperature_at_100_m(index: PlaceIndex) -> None:
    first = sea(index, "Temperature at 100 m in June 2024").plan
    assert first.depth_dbar == 100
    assert sea(index, "and at 200 metres?", first).plan.depth_dbar == 200


def test_two_depths_are_not_dropped_quietly(index: PlaceIndex) -> None:
    result = sea(index, "Temperature at 100 m and 200 m")
    assert result.plan.depth_dbar is None
    assert result.notes == [messages.ONE_DEPTH["en"]]


def test_sea_near_goa_is_not_refused(index: PlaceIndex) -> None:
    result = sea(index, "How warm is the sea near Goa?", request="outside")
    assert result.plan.action == "query" and result.plan.places


def test_groundwater_then_sea_temperature(index: PlaceIndex) -> None:
    got = sea(index, "and sea temperature in 2023?", BEFORE).plan
    assert (got.domain, got.metric) == ("ocean", "temp_c")


def test_latur_taluka_then_and_in_2023_stays_a_taluka(index: PlaceIndex) -> None:
    first = plan(index, "Is Latur taluka safe?").plan
    then = plan(index, "and in 2023?", previous=first, follow_up="continues").plan
    assert then.places[0].level == "unit"


def test_a_list_of_talukas_stays_a_list_in_follow_ups(index: PlaceIndex) -> None:
    question = "Which talukas are above 100% in Pune and Nashik districts?"
    first = plan(index, question, intent="rank").plan
    assert (first.intent, first.category) == ("rank", "over_exploited")
    for words_said in ("and in 2024?", "and in Satara?"):
        then = plan(index, words_said, previous=first, follow_up="continues").plan
        assert (then.intent, then.category) == ("rank", "over_exploited"), words_said
        assert then.group_by == "unit"


def test_order_after_a_plain_count_asks(index: PlaceIndex) -> None:
    first = plan(index, "How many districts are safe?", intent="category_count").plan
    result = plan(index, "which are lowest?", previous=first, follow_up="continues")
    assert result.plan.action == "clarify"
    assert result.pending == first


@pytest.mark.parametrize("question", ["and saline?", "और खारे?", "आणि क्षारयुक्त?"])
def test_and_saline_is_a_category_on_land(index: PlaceIndex, question: str) -> None:
    first = plan(index, "Which talukas turned critical?", intent="category_change").plan
    got = plan(
        index, question, previous=first, follow_up="continues", category="saline"
    ).plan
    assert (got.intent, got.category) == ("category_change", "saline")


def test_naming_the_same_years_again_answers_again(index: PlaceIndex) -> None:
    first = plan(
        index, "Which talukas changed category?", intent="category_change"
    ).plan
    then = plan(index, "since 2024", previous=first, follow_up="continues").plan
    assert (then.action, then.years) == ("query", [2024, 2025])


@pytest.mark.parametrize(
    "question",
    ["जालना में अभी पानी कितनी गहराई पर है?", "जालन्यात सध्या पाणी किती खोलीवर आहे?"],
)
def test_how_deep_the_water_is_in_hindi_and_marathi(question):
    assert words.asks_water_level(question)


@pytest.mark.parametrize(
    "question",
    ["अरब सागर में पानी कितना गहरा है?", "माझ्या विहिरीत पाणी किती खोल आहे?"],
)
def test_the_sea_and_one_well_are_not_sensor_readings(question):
    assert not words.asks_water_level(question)
