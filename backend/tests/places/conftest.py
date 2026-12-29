from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.features.places.matcher import PlaceIndex
from app.features.places.queries import load_aliases
from ingest import ingest_assessments


@pytest.fixture(scope="session")
def index(tmp_path_factory: pytest.TempPathFactory) -> Iterator[PlaceIndex]:
    """The real alias list, read through a read-only connection."""
    path: Path = tmp_path_factory.mktemp("places") / "test.db"
    ingest_assessments.load(path)
    engine = create_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    with engine.connect() as connection:
        yield PlaceIndex(load_aliases(connection))
    engine.dispose()
