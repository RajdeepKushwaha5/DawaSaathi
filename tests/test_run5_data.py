import pytest

from dawasaathi.run5_data import build

MARK = "\n\nUSER:\n"


def row(id_, message):
    return {"id": id_, "message": message, "prompt": "X" + MARK + message, "completion": "{}"}


def test_combines_and_shuffles_without_losing_rows():
    run4 = [row(f"xtrain-{i}", f"m{i}") for i in range(5)]
    lang = [row("xtrain-0-ta-latin", "தமிழ்")]
    rows = build(run4, lang, [row("xval-1", "other")])
    assert sorted(r["id"] for r in rows) == sorted(r["id"] for r in run4 + lang)


def test_refuses_a_localized_validation_message():
    with pytest.raises(AssertionError):
        build([], [row("xval-1-ta-latin", "தமிழ்")], [row("xval-1", "Telma 40")])


def test_refuses_validation_text_under_another_id():
    with pytest.raises(AssertionError):
        build([], [row("xtrain-9-ta-latin", "Telma 40")], [row("xval-1", "Telma 40")])


def test_refuses_duplicate_ids():
    with pytest.raises(AssertionError):
        build([row("a", "1")], [row("a", "2")], [])
