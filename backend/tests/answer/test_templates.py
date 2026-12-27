from app.features.answer import templates


def test_every_sentence_has_three_languages_with_the_same_slots() -> None:
    import string

    for name, texts in templates.TEXTS.items():
        assert set(texts) == {"en", "hi", "mr"}, name
        slots = [
            {f for _, f, _, _ in string.Formatter().parse(t) if f}
            for t in texts.values()
        ]
        assert slots[0] == slots[1] == slots[2], name


def test_unchecked_language_falls_back_to_english() -> None:
    assert templates.output_language("gu") == "en"
    assert templates.output_language("mr") == "mr"


def test_missing_number_is_words_not_zero() -> None:
    assert templates.percent(None, "en") == "not given"
    assert templates.percent(135.34, "en") == "135.34%"
    assert templates.hectare_metres(None, "en") == "not given"
