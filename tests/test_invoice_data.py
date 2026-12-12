"""Invoice layouts follow real Indian bills, and the old "{pack}x{strips}" notation is fixed."""

import json

from dawasaathi.docs_data import facts_visible
from dawasaathi.invoice_data import generate, swap_notation


def test_every_label_number_is_printed_on_the_invoice():
    rows = generate(200, seed=1)
    assert all(facts_visible(r["completion"], r["message"]) for r in rows)


def test_labels_use_qty_as_strips_and_pack_as_tablets_per_strip():
    for row in generate(100, seed=2):
        for item in json.loads(row["completion"])["items"]:
            if item["pack_size"] is not None:
                assert item["pack_size"] >= 2 and item["strips"] >= 1 and item["units"] is None


def test_invoices_use_only_training_brands_and_are_deterministic():
    a, b = generate(20, seed=3), generate(20, seed=3)
    assert [r["message"] for r in a] == [r["message"] for r in b]
    assert all(r["split"] == "train" for r in a)


def test_swap_notation_rewrites_only_matching_pairs():
    completion = json.dumps({"items": [{"brand": "Telma 40", "pack_size": 15, "strips": 2, "units": None,
                                        "amount": 246.0, "doses_per_day": None}]})
    row = {"message": "TELMA 40 15x2 Rs.246.00\nBill 12x3", "prompt": "INSTR\n\nUSER:\nTELMA 40 15x2 Rs.246.00\nBill 12x3",
           "completion": completion}
    fixed = swap_notation(row)
    assert fixed["message"] == "TELMA 40 2x15 Rs.246.00\nBill 12x3"
    assert fixed["prompt"].endswith(fixed["message"]) and fixed["completion"] == completion


def test_swap_notation_leaves_rows_without_the_pattern():
    completion = json.dumps({"items": [{"brand": "Dolo 650", "pack_size": 15, "strips": 1, "units": None,
                                        "amount": 30.0, "doses_per_day": None}]})
    assert swap_notation({"message": "Dolo 650 Tab 15's 1 strip 30.00", "prompt": "x", "completion": completion}) is None
