"""The response, with one widening of core/schema.py.

A table's cells can be words such as category keys (frontend/README.md), so a
series may hold text here. Chart in core/schema.py allows numbers only.
"""

from pydantic import Field

from app.core.schema import Chart, ChatResponse, Series
from app.features.web.shapes import WebAnswer


class CellSeries(Series):
    y: list[float | str | None]


class CellChart(Chart):
    series: list[CellSeries]


class Reply(ChatResponse):
    chart: CellChart | None = Field(default=None)
    # Left out of the reply altogether when there is no web answer.
    web: WebAnswer | None = Field(default=None, exclude_if=lambda w: w is None)
