"""What a web answer looks like in the reply. It is not checked against our data."""

from pydantic import BaseModel, Field


class WebLink(BaseModel):
    title: str
    url: str = Field(pattern=r"^https://")


class WebAnswer(BaseModel):
    text: str  # written by the web model from web pages
    links: list[WebLink]
    ours: str | None = None  # our own figure, written by code
