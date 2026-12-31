"""The shapes that move between the browser, the planner and the database code.

QueryPlan is the contract with the language model: it may only fill these fields,
and anything else is rejected. See docs/02_TRD.md sections 5 and 6.
"""

import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    WithJsonSchema,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

Language = Literal["en", "hi", "mr", "gu", "kn", "kok", "ml"]
Action = Literal["query", "clarify", "refuse"]
Domain = Literal["groundwater", "ocean"]
Intent = Literal[
    "value",
    "compare",
    "trend",
    "rank",
    "category_count",
    "sector_split",
    "profile",
    "timeseries",
    "float_map",
    "coverage",
    "side_by_side",
    "category_change",
]
Metric = Literal[
    "stage_pct",
    "extract_total_ham",
    "recharge_ham",
    "extractable_ham",
    # Set from the words by code, never offered to a model (CODE_METRICS).
    "left_ham",
    "extract_irrigation_ham",
    "extract_domestic_ham",
    "extract_industrial_ham",
    "water_level_m",
    "temp_c",
    "psal",
]
Level = Literal["state", "district", "unit"]
GroupBy = Literal["district", "unit"]
Category = Literal["safe", "semi_critical", "critical", "over_exploited", "saline"]
# With one allowed value Pydantic writes "const", which the Gemini structured output
# page does not list. "enum" is listed.
Basin = Annotated[
    Literal["Arabian Sea"],
    WithJsonSchema({"type": "string", "enum": ["Arabian Sea"]}),
]

OCEAN_METRICS = {"temp_c", "psal"}
CODE_METRICS = {
    "left_ham",
    "extract_irrigation_ham",
    "extract_domestic_ham",
    "extract_industrial_ham",
}
INTENTS_NEEDING_METRIC = {"value", "compare", "trend", "rank", "profile", "timeseries"}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Place(StrictModel):
    level: Level
    name: str = Field(min_length=1, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)  # for a unit only


class QueryPlan(StrictModel):
    action: Action
    language: Language
    domain: Domain | None = None
    intent: Intent | None = None
    metric: Metric | None = None
    places: list[Place] = Field(default_factory=list, max_length=10)
    basin: Basin | None = None
    years: list[int] | None = Field(default=None, max_length=10)  # null: latest
    date_from: datetime.date | None = None
    date_to: datetime.date | None = None
    category: Category | None = None
    group_by: GroupBy | None = None
    limit: int = Field(default=20, ge=1, le=100)
    lowest_first: bool = False  # for a list; read from the words by code
    depth_dbar: int | None = Field(default=None, ge=0, le=2000)  # ocean only
    message: str | None = Field(default=None, max_length=500)
    # "details of Satara": say the other figures too. Left out of the plan when off.
    overview: bool = Field(default=False, exclude_if=lambda on: not on)
    # A tested guess about a month not measured yet. Set from the words by code only,
    # so it is left out of the schema a model is given.
    estimate: SkipJsonSchema[bool] = Field(default=False, exclude_if=lambda on: not on)
    # Sea only, set by code: give one figure for each year, for "is it getting warmer"
    # and for two years compared.
    yearly: SkipJsonSchema[bool] = Field(default=False, exclude_if=lambda on: not on)

    @model_validator(mode="after")
    def check_query(self) -> "QueryPlan":
        """A query must carry enough for the database code to run it."""
        if self.action != "query":
            return self
        if self.domain is None or self.intent is None:
            raise ValueError("a query needs domain and intent")
        if self.intent in INTENTS_NEEDING_METRIC and self.metric is None:
            raise ValueError(f"intent {self.intent} needs a metric")
        if self.metric and (self.metric in OCEAN_METRICS) != (self.domain == "ocean"):
            raise ValueError(f"metric {self.metric} is not in domain {self.domain}")
        if self.intent == "rank" and self.group_by is None:
            raise ValueError("a rank needs group_by")
        return self


class ChatRequest(StrictModel):
    session_id: UUID
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    language: Literal["auto"] | Language = "auto"


class Series(StrictModel):
    name: str
    y: list[float | None]  # None stays a gap in the chart, never 0
    table_only: bool = False  # another unit: listed with the values, never drawn


class Chart(StrictModel):
    kind: Literal["stat", "bar", "hbar", "line", "stacked", "profile", "table"]
    x: list[str | float | None]
    series: list[Series]
    x_label: str = ""
    y_label: str = ""
    invert_y: bool = False
    thresholds: list[float] = Field(default_factory=list)


class MapPoint(StrictModel):
    lat: float
    lon: float
    label: str
    category: Category | None = None


class MapData(StrictModel):
    points: list[MapPoint]


class Source(StrictModel):
    title: str
    url: str = Field(pattern=r"^https://")
    period: str
    retrieved_on: str


class QueryInfo(StrictModel):
    id: str
    plan: QueryPlan
    sql: str
    row_count: int


class ChatResponse(StrictModel):
    type: Literal["answer", "clarify", "refuse"]
    language: Language
    text: str
    chart: Chart | None = None
    map: MapData | None = None
    sources: list[Source] = Field(default_factory=list)
    query: QueryInfo | None = None
    warnings: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
