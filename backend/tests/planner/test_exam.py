"""The 300 question exam must stay whole and match the cases it is made from."""

from collections import Counter
from pathlib import Path

from app.features.planner.score import likely_range, load_rows
from training.make_golden import OUT, rows


def test_the_file_matches_the_cases():
    held = load_rows(Path(OUT))
    assert [(r.id, r.q) for r in held] == [(r["id"], r["q"]) for r in rows()]


def test_a_hundred_questions_in_each_language():
    held = load_rows(Path(OUT))
    assert Counter(r.lang for r in held) == {"en": 100, "hi": 100, "mr": 100}
    actions = Counter(r.expect.action for r in held if r.lang == "en")
    assert actions == {"query": 80, "refuse": 16, "clarify": 4}


def test_likely_range_narrows_with_more_questions():
    assert likely_range(13, 15) == (62, 96)
    assert likely_range(80, 100) == (71, 87)
