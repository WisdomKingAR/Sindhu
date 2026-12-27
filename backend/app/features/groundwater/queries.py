"""The only SQL in this feature. The connection it is given is read-only."""

from typing import NamedTuple

from sqlalchemy import Connection, text

from app.core.schema import Place


class Row(NamedTuple):
    unit_id: str
    district: str
    unit_name: str
    assessment_year: int
    recharge_ham: float | None
    extractable_ham: float | None
    extract_irrigation_ham: float | None
    extract_domestic_ham: float | None
    extract_industrial_ham: float | None
    extract_total_ham: float | None
    assessed_as: str | None
    stage_pct: float | None
    category: str | None
    source_id: str


_SELECT = (
    "SELECT u.unit_id, u.district, u.unit_name, g.assessment_year, g.recharge_ham,"
    " g.extractable_ham, g.extract_irrigation_ham, g.extract_domestic_ham,"
    " g.extract_industrial_ham, g.extract_total_ham, g.assessed_as, g.stage_pct,"
    " g.category, g.source_id"
    " FROM gw_assessment g JOIN unit u ON u.unit_id = g.unit_id"
    " WHERE u.state = :state"
)
_ORDER = " ORDER BY u.district, u.unit_name, g.assessment_year"

# One fixed statement per place level.
ROWS = {
    "state": _SELECT + _ORDER,
    "district": _SELECT + " AND u.district = :district" + _ORDER,
    "unit": _SELECT + " AND u.district = :district AND u.unit_name = :unit" + _ORDER,
}
YEARS = "SELECT DISTINCT assessment_year FROM gw_assessment ORDER BY assessment_year"
SOURCE = "SELECT title, url, retrieved_on FROM source WHERE source_id = :id"


def place_rows(connection: Connection, place: Place) -> list[Row]:
    """All years for one place."""
    params = {"state": place.state or place.name}
    if place.level == "district":
        params["district"] = place.name
    elif place.level == "unit":
        params |= {"district": place.district, "unit": place.name}
    return [Row(*r) for r in connection.execute(text(ROWS[place.level]), params)]


def held_years(connection: Connection) -> list[int]:
    return list(connection.execute(text(YEARS)).scalars())


def source(connection: Connection, source_id: str) -> tuple[str, str, str]:
    return tuple(connection.execute(text(SOURCE), {"id": source_id}).one())
