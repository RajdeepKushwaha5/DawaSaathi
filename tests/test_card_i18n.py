import json
from pathlib import Path

import pytest

from dawasaathi.card_i18n import STRINGS, answer_in
from dawasaathi.dataset import answer
from dawasaathi.engine import load_catalog
from dawasaathi.pipeline import parse_extraction, run, to_fact, to_line

DATA = Path(__file__).resolve().parent.parent / "data"


def cards() -> list[list]:
    catalog = load_catalog()
    rows = [json.loads(line) for line in (DATA / "extract3k" / "val.jsonl").open(encoding="utf-8")]
    return [[to_line(to_fact(item), catalog) for item in parse_extraction(r["completion"])] for r in rows]


def test_hindi_card_is_byte_identical_to_the_original_template():
    for lines in cards():
        assert answer_in(lines, "hi") == answer(lines)


@pytest.mark.parametrize("lang", sorted(STRINGS))
def test_every_language_renders_every_validation_card(lang):
    for lines in cards():
        text = answer_in(lines, lang)
        assert text.splitlines()[0] == STRINGS[lang]["title"] and "{" not in text


def test_every_language_has_the_same_keys():
    keys = set(STRINGS["hi"])
    assert all(set(t) == keys for t in STRINGS.values())


def test_numbers_survive_translation():
    card = run([{"brand": "Telma 40", "pack_size": 15, "strips": 1, "units": None, "amount": 123.0, "doses_per_day": 1}]).text
    numbers = {"8.20", "1.24", "208.86"}
    assert all(n in card for n in numbers)
