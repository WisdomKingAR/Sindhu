"""The reply to an estimate question, from a made up table."""

import datetime
import shutil
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.core.db import make_engine
from app.core.schema import ChatRequest
from app.features.chat import service
from app.features.planner import words
from ingest import build_estimates


def row(kind: str, place: str, target: str, value: float) -> dict:
    return {
        "kind": kind,
        "place": place,
        "target": target,
        "value": value,
        "low": value - 1,
        "high": value + 2,
        "data_from": "2016" if kind == "water" else "2005-01-15",
        "data_to": "2025" if kind == "water" else "2026-12-30",
        "used": 41,
        "tested_miss": 1.04 if kind == "water" else 0.26,
        "naive_miss": 1.27 if kind == "water" else 0.44,
        "inside": 0.75,
        "source_id": "nwdp_gw_manual" if kind == "water" else "argo_surface",
        "built_on": "2026-12-31",
    }


@pytest.fixture
def path(database: Path, tmp_path: Path) -> Path:
    copy = tmp_path / "test.db"
    shutil.copy(database, copy)
    engine = create_engine(f"sqlite:///{copy.as_posix()}")
    with engine.begin() as connection:
        build_estimates.save(
            connection,
            [
                row("water", "Pune", "2027-10", 6.24),
                row("sea", "Arabian Sea", "2027-01", 26.93),
            ],
            {"water": "2026-12-30", "sea": "2026-12-31"},
        )
    engine.dispose()
    return copy


@pytest.fixture(autouse=True)
def today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(words, "today", lambda: datetime.date(2026, 12, 31))
    service.sessions.clear()
    service.answers.clear()


def ask(path: Path, message: str, session: uuid.UUID | None = None):
    engine = make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")

    def decide(*_):
        raise AssertionError("no model call for an estimate")

    request = ChatRequest(session_id=session or uuid.uuid4(), message=message)
    reply = service.reply_to(request, engine, None, decide)
    engine.dispose()
    return reply


@pytest.mark.parametrize(
    ("question", "language", "says"),
    [
        ("estimate water level in Pune next October", "en", "not a measurement"),
        ("पुणे में अगले साल भूजल स्तर का अनुमान बताओ", "hi", "माप नहीं"),
        ("पुढच्या वर्षी पुण्यात भूजल किती खोल असेल?", "mr", "मोजमाप नाही"),
    ],
)
def test_a_water_answer(path: Path, question: str, language: str, says: str) -> None:
    reply = ask(path, question)
    assert (reply.type, reply.language, reply.chart) == ("answer", language, None)
    for part in (says, "6.2", "5.2", "8.2", "1.04", "1.27", "75", "41", "2025"):
        assert part in reply.text
    (source,) = reply.sources
    assert source.period == "2016 to 2025" and source.url.startswith("https://")


@pytest.mark.parametrize(
    ("question", "language"),
    [
        ("predict arabian sea temperature next month", "en"),
        ("अगले महीने अरब सागर का तापमान कितना होगा?", "hi"),
        ("पुढच्या महिन्यात अरबी समुद्राचे तापमान किती असेल?", "mr"),
    ],
)
def test_a_sea_answer(path: Path, question: str, language: str) -> None:
    reply = ask(path, question)
    assert (reply.type, reply.language, reply.chart) == ("answer", language, None)
    for part in ("26.93", "25.93", "28.93", "0.26", "0.44", "30-12-2026"):
        assert part in reply.text
    assert reply.sources[0].period == "2005-01-15 to 2026-12-30"


def test_a_taluka_gets_the_district_and_says_so(path: Path) -> None:
    reply = ask(path, "estimate water level of Baramati taluka")
    assert reply.type == "answer" and "Pune: " in reply.text
    assert any("Pune district" in note for note in reply.warnings)


def test_a_district_without_a_row_is_refused(path: Path) -> None:
    reply = ask(path, "estimate water level in Latur")
    assert reply.type == "refuse" and "Latur" in reply.text


def test_no_table_is_refused(database: Path) -> None:
    reply = ask(database, "estimate water level in Pune")
    assert reply.type == "refuse" and "cannot predict" in reply.text


def test_a_month_that_is_over_is_refused(path: Path, monkeypatch) -> None:
    monkeypatch.setattr(words, "today", lambda: datetime.date(2027, 2, 1))
    reply = ask(path, "estimate arabian sea temperature")
    assert reply.type == "refuse" and "26.93" not in reply.text


def test_which_district_then_its_estimate(path: Path) -> None:
    session = uuid.uuid4()
    assert ask(path, "predict the water depth next October", session).type == "clarify"
    reply = ask(path, "Pune", session)
    assert reply.type == "answer" and "6.2" in reply.text


def test_explaining_again_repeats_the_estimate(path: Path) -> None:
    session = uuid.uuid4()
    first = ask(path, "estimate water level in Pune", session)
    assert ask(path, "explain in simple words", session).text == first.text
