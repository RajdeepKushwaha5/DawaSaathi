"""Real-bill scorer: every outcome is correct, asked or confidently wrong, judged per bill."""

import json

from dawasaathi.bills_eval import is_optional, line_ok, score_one

LABEL = {"id": "bill-x", "required": [{"brand": "Dulane 20", "qty": 3, "pack": 10, "amounts": [211.50, 236.88]}],
         "optional": ["Kozilite H cream"]}
SOURCE = "3 DULANE 20 TAB 1X10 TAB 105.00 75.00 211.50 236.88\n1 KOZILITE H CREAM 20GM 222.42"


def raw(*items):
    return json.dumps({"items": [dict({"brand": None, "pack_size": None, "strips": None, "units": None,
                                       "amount": None, "doses_per_day": None}, **i) for i in items]})


def test_line_ok_accepts_strips_or_units_and_any_printed_amount():
    gold = LABEL["required"][0]
    assert line_ok(gold, {"strips": 3, "pack_size": 10, "units": None, "amount": 236.88})
    assert line_ok(gold, {"strips": None, "pack_size": 10, "units": 30, "amount": 211.5})
    assert not line_ok(gold, {"strips": 30, "pack_size": 10, "units": None, "amount": 211.5})
    assert not line_ok(gold, {"strips": 3, "pack_size": 10, "units": None, "amount": 75.0})


def test_unreadable_amount_is_not_checked():
    gold = {"brand": "Crinis Gold", "qty": 2, "pack": 10, "amounts": None}
    assert line_ok(gold, {"strips": 2, "pack_size": 10, "units": None, "amount": 239.13})


def test_correct_when_every_line_is_right_and_optional_items_are_not_invented():
    row = score_one(LABEL, raw({"brand": "Dulane 20", "strips": 3, "pack_size": 10, "amount": 211.5},
                               {"brand": "Kozilite H cream", "strips": 1, "amount": 222.42}), SOURCE)
    assert row["found"] == 1 and row["line_ok"] == 1 and row["invented"] == []


def test_wrong_quantity_is_not_a_correct_line():
    row = score_one(LABEL, raw({"brand": "Dulane 20", "strips": 30, "pack_size": 10, "amount": 211.5}), SOURCE)
    assert row["found"] == 1 and row["line_ok"] == 0 and row["outcome"] != "correct"


def test_optional_products_match_on_brand_words_but_junk_does_not():
    assert is_optional("Megaheal cream", "Megaheal 15 GM")
    assert is_optional("Minokem N solution", "Minokem N 2%")
    assert is_optional("Encicarb injection", "Encicarb 500")
    assert not is_optional("Megaheal cream", "Sunp")
    assert not is_optional("Zycof-X syrup", "Cefiza 200")


def test_missing_medicine_is_never_correct():
    row = score_one(LABEL, raw({"brand": "Kozilite H cream", "strips": 1, "amount": 222.42}), SOURCE)
    assert row["found"] == 0 and row["outcome"] != "correct"
