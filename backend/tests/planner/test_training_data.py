from pathlib import Path

import pytest

from training.make_data import BACKEND, build, normal, test_questions

pytestmark = pytest.mark.skipif(
    not Path(BACKEND / "data" / "sindhu.db").exists(), reason="no database"
)


def test_no_test_question_is_trained_on() -> None:
    held = set(test_questions())
    texts = [normal(r["prompt"].split("\n")[0].removeprefix("Sort: ")) for r in build()]
    assert len(texts) > 3000 and not held & set(texts)
