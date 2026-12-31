"""Ocean questions in 2027, before any 2027 reading is loaded."""

import datetime

from app.features.ocean import service
from tests.ocean.test_service import conn, plan  # noqa: F401  made-up 2024 and 2025


def test_latest_answers_from_the_newest_data_held(conn) -> None:  # noqa: F811
    result = service.run(plan("float_map"), "en", conn)
    assert result["chart"]["x"] == ["1 (2025-02-01)"]


def test_a_month_with_no_year_means_the_newest_one_held(conn) -> None:  # noqa: F811
    march = plan(
        "float_map",
        date_from=datetime.date(2027, 3, 1),
        date_to=datetime.date(2027, 3, 31),
    )
    result = service.run(march, "en", conn)
    assert result["status"] == "answer"
    assert result["sources"][0]["period"] == "2024-03-05 to 2024-03-05"


def test_a_named_year_is_never_moved(conn) -> None:  # noqa: F811
    march = plan(
        "float_map",
        years=[2027],
        date_from=datetime.date(2027, 3, 1),
        date_to=datetime.date(2027, 3, 31),
    )
    assert service.run(march, "en", conn)["status"] == "refuse"
