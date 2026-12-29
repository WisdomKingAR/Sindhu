"""Whole questions, from the words typed to the reply. Only the model is replaced.

Each test is named after what the user asks. The picks are what the decision model
would choose, so these test our code and not the model.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fakes import FakeDecide
from sqlalchemy import Engine, text

from app.core import db
from app.core.schema import ChatRequest
from app.features.chat import route, service
from app.features.chat.shapes import Reply
from app.features.planner import messages
from ingest import ingest_assessments

RANK = {"intent": "rank"}
COUNT = {"intent": "category_count"}
NEXT = {"follow_up": "continues"}


class Chat:
    """One browser session."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.session = uuid.uuid4()
        self.calls = 0

    def ask(self, question: str, language: str = "auto", **picks: object) -> Reply:
        request = ChatRequest(
            session_id=self.session, message=question, language=language
        )
        fake = FakeDecide(**picks)
        reply = service.reply_to(request, self.engine, None, fake)
        self.calls = len(fake.calls)
        return reply

    @property
    def plan(self):
        return service.sessions.get(str(self.session)).plan


@pytest.fixture(scope="module")
def engine(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Engine]:
    path: Path = tmp_path_factory.mktemp("questions") / "test.db"
    ingest_assessments.load(path)
    made = db.make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    yield made
    made.dispose()


@pytest.fixture
def chat(engine: Engine) -> Chat:
    route.reset_state()
    return Chat(engine)


def warned(reply: Reply, *parts: str) -> bool:
    return any(all(part in w for part in parts) for w in reply.warnings)


# 1. lists of talukas


@pytest.mark.parametrize(
    "question",
    [
        "Which talukas in Pune and Satara districts have the highest stage?",
        "Which taluka in Pune and Satara is worst?",
        "पुणे और सातारा जिलों के कौन से तालुके सबसे ज़्यादा दोहित हैं?",
    ],
)
@pytest.mark.parametrize("intent", ["rank", "compare"])
def test_talukas_in_pune_and_satara(chat: Chat, question: str, intent: str) -> None:
    reply = chat.ask(question, intent=intent)
    assert reply.query.plan.intent == "rank"
    assert reply.query.plan.group_by == "unit"
    assert len(reply.chart.x) == 20  # talukas, not two districts


def test_compare_latur_and_nanded_talukas(chat: Chat) -> None:
    reply = chat.ask("Compare Latur and Nanded talukas", intent="compare")
    assert reply.chart.x == ["Latur", "Nanded"]
    assert [p.level for p in reply.query.plan.places] == ["unit", "unit"]


def test_compare_karad_and_miraj_talukas(chat: Chat) -> None:
    reply = chat.ask("Which of Karad and Miraj talukas is higher?", **RANK)
    assert reply.query.plan.intent == "compare"


# 2. "Which one?"


def test_khed_recharge_2024_then_the_button(chat: Chat) -> None:
    chat.ask("Is Nashik district safe in 2023?")
    reply = chat.ask("Recharge in Khed taluka in 2024", metric="recharge_ham")
    assert reply.type == "clarify"
    assert reply.suggestions == [
        "Khed taluka, Pune district",
        "Khed taluka, Ratnagiri district",
    ]
    answer = chat.ask(reply.suggestions[1])
    assert chat.calls == 0  # the button needs no model
    got = answer.query.plan
    assert (got.metric, got.years) == ("recharge_ham", [2024])
    assert "Khed (Ratnagiri)" in answer.text


def test_the_button_changes_only_the_place_we_asked_about(chat: Chat) -> None:
    reply = chat.ask("Compare Baramati and Khed talukas", intent="compare")
    answer = chat.ask(reply.suggestions[0])
    assert answer.chart.x == ["Baramati", "Khed (Pune)"]


def test_two_unclear_places_are_asked_one_by_one(chat: Chat) -> None:
    first = chat.ask("Compare Karjat and Khed talukas", intent="compare")
    second = chat.ask(first.suggestions[1])
    assert second.type == "clarify" and "Khed" in second.text
    answer = chat.ask(second.suggestions[0])
    assert answer.chart.x == ["Karjat (Raigad)", "Khed (Pune)"]


def test_khed_then_typing_only_the_district(chat: Chat) -> None:
    chat.ask("Is Khed taluka safe?")
    assert chat.ask("Pune").query.plan.places[0].name == "Khed"


def test_a_marathi_button_keeps_marathi(chat: Chat) -> None:
    reply = chat.ask("कर्जत तालुका सुरक्षित आहे का?", language="mr")
    assert reply.suggestions[1] == "Karjat तालुका, Raigad जिल्हा"
    assert chat.ask(reply.suggestions[1]).language == "mr"


def test_and_in_2023_after_an_unanswered_question(chat: Chat) -> None:
    """The older question about Nashik must not come back."""
    chat.ask("Is Nashik district safe in 2024?")
    chat.ask("Is Khed taluka safe?")
    reply = chat.ask("and in 2023?", request="missing", **NEXT)
    assert reply.type == "clarify" and "Khed" in reply.text
    assert chat.ask(reply.suggestions[0]).query.plan.years == [2023]


def test_recharge_in_2024_then_the_place(chat: Chat) -> None:
    reply = chat.ask(
        "What was the recharge in 2024?", request="missing", metric="recharge_ham"
    )
    assert reply.type == "clarify"
    got = chat.ask("Dhule").query.plan
    assert (got.metric, got.years) == ("recharge_ham", [2024])


def test_an_old_question_does_not_survive_a_refusal(chat: Chat) -> None:
    chat.ask("Recharge in Satara district in 2024", metric="recharge_ham")
    chat.ask("Is Pune district safe in 2019?")
    reply = chat.ask("and in 2023?", request="missing", **NEXT)
    assert "Pune" in reply.text and "Satara" not in reply.text


# 3. places we cannot read


@pytest.mark.parametrize(
    ("question", "region"),
    [
        ("Which talukas in Vidarbha are critical?", "Vidarbha"),
        ("विदर्भातील कोणते तालुके शोषित आहेत?", "विदर्भातील"),
        ("मराठवाड्यात किती तालुके शोषित आहेत?", "मराठवाड्यात"),
        ("How is groundwater in Western Maharashtra?", "Western Maharashtra"),
        ("konkan madhe kiti taluke safe aahet", "konkan"),
        ("Is Nagpur division safe?", "Nagpur division"),
        ("खानदेश में कितने तालुके सुरक्षित हैं?", "खानदेश"),
    ],
)
def test_regions_are_refused(chat: Chat, question: str, region: str) -> None:
    reply = chat.ask(question, **RANK, category="critical")
    assert reply.type == "refuse"
    assert region in reply.text


@pytest.mark.parametrize(
    ("question", "name"),
    [
        ("Compare Pune, Belgaum and Satara", "Belgaum"),
        ("pune aur belgaum mein kiska stage zyada hai", "belgaum"),
        ("Compare Pune with Xyzabad", "Xyzabad"),
        ("Which talukas in belgaum are critical?", "belgaum"),
        ("How many talukas are critical in Hinjewadi?", "Hinjewadi"),
        ("बेळगावमध्ये किती तालुके शोषित आहेत?", "बेळगावमध्ये"),
        ("पुणे और बेलगाम में कितने तालुके गंभीर हैं?", "बेलगाम"),
        ("Belgaum stage", "Belgaum"),
        ("Is Navi Mumbai safe?", "Navi Mumbai"),
        ("नवी मुंबईत पाणी सुरक्षित आहे का?", "नवी मुंबईत"),
    ],
)
@pytest.mark.parametrize("intent", ["rank", "compare", "value"])
def test_a_name_we_cannot_read_is_asked_about(
    chat: Chat, question: str, name: str, intent: str
) -> None:
    reply = chat.ask(question, intent=intent)
    assert reply.type == "clarify"
    assert name in reply.text


def test_hinjewadi_in_pune_is_mentioned(chat: Chat) -> None:
    reply = chat.ask("Is Hinjewadi in Pune district safe?")
    assert warned(reply, "Hinjewadi")


def test_what_about_belgaum_does_not_reuse_the_old_place(chat: Chat) -> None:
    chat.ask("Is Pune district safe in 2024?")
    reply = chat.ask("what about belgaum?", **NEXT)
    assert reply.type == "clarify" and "belgaum" in reply.text


def test_satara_and_an_unread_name_then_a_real_one(chat: Chat) -> None:
    chat.ask("Compare Satara and Belgaum", intent="compare")
    reply = chat.ask("Sangli")
    assert reply.chart.x == ["Satara district", "Sangli district"]


# 4. direction


@pytest.mark.parametrize(
    ("question", "lowest"),
    [
        ("Which districts have the minimum stage?", True),
        ("न्यूनतम दोहन वाले जिले", True),
        ("सबसे निम्न स्तर वाले जिले", True),
        ("किमान उपसा असलेले जिल्हे", True),
        ("Which districts are safest?", True),
        ("सबसे सुरक्षित जिले कौन से हैं?", True),
        ("Which districts are the least safe?", False),
        ("सबसे कम सुरक्षित जिले", False),
        ("Rank districts by stage", False),
        ("Rank at least 5 districts by stage", False),
    ],
)
def test_lowest_or_highest_first(chat: Chat, question: str, lowest: bool) -> None:
    figures = chat.ask(question, **RANK, group_by="district").chart.series[0].y
    assert figures == sorted(figures, reverse=not lowest)


def test_lowest_first_is_kept_for_the_next_year(chat: Chat) -> None:
    chat.ask("Which 5 districts have the lowest stage?", **RANK)
    reply = chat.ask("and in 2023?", request="missing", **NEXT)
    assert "lowest first" in reply.text and len(reply.chart.x) == 5
    assert "highest first" in chat.ask("and the highest?", **NEXT).text


# 5. several years


def test_how_many_critical_in_2023_and_2025(chat: Chat) -> None:
    reply = chat.ask(
        "How many talukas were critical in 2023 and 2025?", **COUNT, category="critical"
    )
    assert "2023" in reply.text and "2025" in reply.text
    assert [s.period for s in reply.sources] == ["2023 assessment", "2025 assessment"]
    assert warned(reply, "chart", "2025")


def test_farming_use_in_2024_and_2025(chat: Chat) -> None:
    reply = chat.ask(
        "Farming use in Latur district in 2024 and 2025", intent="sector_split"
    )
    assert "2024" in reply.text and "2025" in reply.text


def test_top_districts_in_2023_and_2024(chat: Chat) -> None:
    reply = chat.ask("Top 5 districts in 2023 and 2024", **RANK)
    assert warned(reply, "2023, 2024", "2024 only")


# 6. moves into and out of a category


def test_which_talukas_stopped_being_safe(chat: Chat, engine: Engine) -> None:
    reply = chat.ask(
        "Which talukas moved out of critical since 2024?",
        intent="category_change",
        category="critical",
    )
    sql = text(
        "SELECT COUNT(*) FROM gw_assessment a JOIN gw_assessment b"
        " ON b.unit_id = a.unit_id AND b.assessment_year = 2025"
        " WHERE a.assessment_year = 2024 AND a.assessed_as = b.assessed_as"
        " AND a.category <> b.category AND 'critical' IN (a.category, b.category)"
    )
    with engine.connect() as connection:
        expected = connection.execute(sql).scalar()
    assert expected and len(reply.chart.x) == expected
    assert "Critical" in reply.text


def test_no_move_into_saline_is_not_no_change(chat: Chat) -> None:
    reply = chat.ask(
        "Which talukas became saline?", intent="category_change", category="saline"
    )
    assert "Saline" in reply.text and "7" in reply.text


# 7. limits and percentages


@pytest.mark.parametrize(
    ("question", "status", "category"),
    [
        ("Which talukas are above 100%?", "answer", "over_exploited"),
        ("Which talukas are below 70 percent?", "answer", "safe"),
        ("How many talukas are between 70% and 90%?", "answer", "semi_critical"),
        ("किन तालुकों का स्तर 100% से ज़्यादा है?", "answer", "over_exploited"),
        ("Which talukas are above 85%?", "refuse", None),
        ("Which talukas are above 70%?", "refuse", None),
        ("90 टक्क्यांपेक्षा जास्त असलेले तालुके", "refuse", None),
        ("Districts with recharge of more than 5000 ham", "refuse", None),
    ],
)
def test_above_a_percentage(
    chat: Chat, question: str, status: str, category: str | None
) -> None:
    reply = chat.ask(question, **RANK)
    assert reply.type == status
    if category:
        assert reply.query.plan.category == category


# 8. places without figures


def test_compare_mumbai_and_pune_in_2023(chat: Chat) -> None:
    reply = chat.ask("Compare Mumbai and Pune districts in 2023", intent="compare")
    assert reply.chart.x == ["Pune district"]
    assert warned(reply, "Mumbai district", "2023")


def test_trend_of_mumbai_and_pune(chat: Chat) -> None:
    reply = chat.ask("Trend for Mumbai and Pune districts", intent="trend")
    assert warned(reply, "Mumbai district", "2023")


@pytest.mark.parametrize("picks", [{}, RANK, {"intent": "trend"}])
def test_recharge_in_2023(chat: Chat, picks: dict) -> None:
    reply = chat.ask(
        "Recharge in Pune district in 2023", metric="recharge_ham", **picks
    )
    said = " ".join([reply.text, *reply.warnings])
    assert "The 2023 report gives no recharge" in said


# 9. follow-ups


def test_district_ranking_then_and_in_pune(chat: Chat) -> None:
    chat.ask("Top 5 districts by stage", **RANK, group_by="district")
    reply = chat.ask("and in Pune?", **NEXT)
    assert reply.query.plan.group_by == "unit"
    assert len(reply.chart.x) == 5


def test_change_then_since_2023(chat: Chat) -> None:
    chat.ask("Which talukas changed category?", intent="category_change")
    reply = chat.ask("since 2023?", request="missing", **NEXT)
    assert reply.query.plan.years == [2023, 2025]


def test_top_3_as_a_follow_up(chat: Chat) -> None:
    chat.ask("Rank districts by stage", **RANK, group_by="district")
    assert len(chat.ask("only top 3", **NEXT).chart.x) == 3


@pytest.mark.parametrize(
    ("question", "picks"),
    [
        ("and recharge in Satara?", {"metric": "recharge_ham"}),
        ("and the trend in Satara?", {}),
    ],
)
def test_a_change_we_cannot_make_is_asked_about(
    chat: Chat, question: str, picks: dict
) -> None:
    chat.ask("How many talukas in Pune are critical?", **COUNT, category="critical")
    assert chat.ask(question, **NEXT, **picks).type == "clarify"


# 11. names and comparing


@pytest.mark.parametrize(
    ("question", "name", "district"),
    [
        ("Is Jalgaon Jamod taluka safe?", "Jalgaon", "Buldhana"),
        ("Is Jalgaon Jamod safe?", "Jalgaon", "Buldhana"),
        ("जळगाव जामोद सुरक्षित आहे का?", "Jalgaon", "Buldhana"),
        ("Is North Solapur safe?", "N.Solapur", "Solapur"),
        ("Is Solapur South taluka safe?", "S.Solapur", "Solapur"),
        ("उत्तर सोलापूर तालुका सुरक्षित आहे का?", "N.Solapur", "Solapur"),
        ("दक्षिण सोलापूरमध्ये पाणी किती?", "S.Solapur", "Solapur"),
    ],
)
def test_names_of_two_words(
    chat: Chat, question: str, name: str, district: str
) -> None:
    place = chat.ask(question).query.plan.places[0]
    assert (place.name, place.district) == (name, district)


def test_repeated_names_show_their_district_in_a_ranking(chat: Chat) -> None:
    reply = chat.ask("Rank talukas of Pune and Ratnagiri districts", **RANK)
    assert "Khed (Pune)" in reply.text or "Khed (Ratnagiri)" in reply.text
    assert "Khed" not in reply.chart.x


def test_compare_mumbai_and_satara(chat: Chat) -> None:
    reply = chat.ask("Compare Mumbai and Satara districts", intent="compare")
    assert warned(reply, "urban_area", "watershed", "not directly comparable")


@pytest.mark.parametrize(
    "question",
    [
        "Which talukas in Satara are most critical?",
        "सातारा के सबसे गंभीर तालुके कौन से हैं?",
        "साताऱ्यातील सर्वात शोषित तालुके",
    ],
)
def test_most_critical_is_an_order_not_a_filter(chat: Chat, question: str) -> None:
    reply = chat.ask(question, **RANK, category="critical")
    assert reply.query.plan.category is None
    assert len(reply.chart.x) == 11


def test_district_with_the_most_critical_talukas(chat: Chat) -> None:
    question = "Which district has the most critical talukas?"
    reply = chat.ask(question, **RANK, category="critical")
    assert reply.type == "refuse"
    assert reply.text == messages.COUNT_RANK["en"]


# 12. coverage and the cache


def test_what_do_you_hold_for_pune(chat: Chat) -> None:
    reply = chat.ask("What data do you hold for Pune district?", intent="coverage")
    assert "Pune district" in reply.text and "2025: 14" in reply.text


def test_a_new_load_of_the_data_is_not_answered_from_the_old_cache(
    chat: Chat, monkeypatch: pytest.MonkeyPatch
) -> None:
    chat.ask("Is Pune district safe?")
    first = chat.calls
    other = Chat(chat.engine)
    other.ask("Is Pune district safe?")
    monkeypatch.setattr(service, "data_version", lambda connection: 1)
    newer = Chat(chat.engine)
    newer.ask("Is Pune district safe?")
    assert (first, other.calls, newer.calls) == (1, 0, 1)
