"""The response, with one widening of core/schema.py.

A table's cells can be words such as category keys (frontend/README.md), so a
series may hold text here. Chart in core/schema.py allows numbers only.
"""

from pydantic import Field

from app.core.schema import Chart, ChatResponse, Series


class CellSeries(Series):
    y: list[float | str | None]


class CellChart(Chart):
    series: list[CellSeries]


class Reply(ChatResponse):
    chart: CellChart | None = Field(default=None)
