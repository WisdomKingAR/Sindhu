"""'Talukas near the Arabian Sea' is read as the coastal districts, not dropped."""

import pytest

from app.features.planner.words import near_coast


@pytest.mark.parametrize(
    "question",
    [
        "which taluka near arabian sea have high ground water reserves",
        "top talukas in coastal Maharashtra",
        "groundwater in Konkan talukas",
        "talukas near the sea with the most water",
        "अरबी समुद्राजवळील तालुके",
        "तटीय तालुकाओं में सबसे अधिक भूजल",
    ],
)
def test_coast_words(question):
    assert near_coast(question)


@pytest.mark.parametrize(
    "question",
    [
        "which talukas have the highest groundwater",
        "talukas in Latur by stage of extraction",
        "which season has the most recharge",
    ],
)
def test_other_questions(question):
    assert not near_coast(question)
