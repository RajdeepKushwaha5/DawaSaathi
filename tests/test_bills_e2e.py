import json

from dawasaathi.bills_e2e import score_bill
from dawasaathi.engine import load_catalog


def _as_prediction(label: dict) -> str:
    items = [{"brand": g["brand"], "pack_size": g["pack"], "strips": g["qty"], "units": None,
              "amount": (g["amounts"] or [None])[-1], "doses_per_day": None} for g in label["required"]]
    return json.dumps({"items": items})


def test_reading_the_label_exactly_gives_every_checkable_verdict_right():
    label = {"id": "t-1", "required": [{"brand": "Telma 40", "qty": 1, "pack": 15, "amounts": [123.0]}], "optional": []}
    row = score_bill(label, _as_prediction(label), "TELMA 40 TAB 1*15 1 123.00", load_catalog())
    assert row["right"] == row["checkable"]


def test_unreadable_output_answers_nothing_right():
    label = {"id": "t-2", "required": [{"brand": "Telma 40", "qty": 1, "pack": 15, "amounts": [123.0]}], "optional": []}
    row = score_bill(label, "not json", "TELMA 40 TAB 1*15 1 123.00", load_catalog())
    assert row["right"] == 0 and row["asked"]
