from app.features.groundwater import queries


def test_table_and_column_names_are_fixed() -> None:
    for sql in queries.ROWS.values():
        assert "{" not in sql and "FROM gw_assessment g" in sql
    assert set(queries.ROWS) == {"state", "district", "unit"}
