"""SQL for health and the catalog. Fixed statements, read-only connection."""

from sqlalchemy import Connection, text
from sqlalchemy.exc import OperationalError

STATES = "SELECT DISTINCT state FROM unit ORDER BY state"
BASINS = "SELECT DISTINCT basin FROM argo_profile ORDER BY basin"
DATES = "SELECT MIN(time), MAX(time) FROM argo_profile"


def states(connection: Connection) -> list[str]:
    return list(connection.execute(text(STATES)).scalars())


def ocean_coverage(connection: Connection) -> tuple[list[str], dict | None]:
    """Basins and date range. Empty when the ocean tables are missing or bare."""
    try:
        basins = list(connection.execute(text(BASINS)).scalars())
        first, last = connection.execute(text(DATES)).one()
    except OperationalError:
        return [], None
    return basins, {"from": first[:10], "to": last[:10]} if first else None
