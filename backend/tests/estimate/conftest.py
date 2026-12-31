from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.features.places.matcher import PlaceIndex
from app.features.places.queries import load_aliases
from ingest import ingest_assessments


@pytest.fixture(scope="session")
def database(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("estimate") / "test.db"
    ingest_assessments.load(path)
    return path


@pytest.fixture(scope="session")
def index(database: Path) -> Iterator[PlaceIndex]:
    engine = create_engine(f"sqlite:///file:{database.as_posix()}?mode=ro&uri=true")
    with engine.connect() as connection:
        yield PlaceIndex(load_aliases(connection))
    engine.dispose()
