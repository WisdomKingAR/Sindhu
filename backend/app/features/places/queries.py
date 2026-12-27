"""The only SQL in this feature. The connection it is given is read-only."""

from typing import NamedTuple

from sqlalchemy import Connection, text


class Alias(NamedTuple):
    alias: str
    level: str
    state: str
    district: str
    canonical: str


def load_aliases(connection: Connection) -> list[Alias]:
    """Read every spelling. `lang` is left out on purpose: people mix scripts."""
    rows = connection.execute(
        text("SELECT alias, level, state, district, canonical FROM place_alias")
    )
    return [Alias(*row) for row in rows]
