"""Invariants of the generated data: no leakage, no invented numbers, safety always present."""

import json
import re
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parent.parent / "data"
pytestmark = pytest.mark.skipif(not (DATA / "train.jsonl").exists(), reason="run python -m dawasaathi.dataset first")


def rows(name):
    return [json.loads(line) for line in (DATA / f"{name}.jsonl").open(encoding="utf-8")]


def brands(rs):
    return {e["brand"] for r in rs for e in r["expected"] if e["status"] != "cannot_verify"}


def test_validation_brands_never_appear_in_training():
    assert not brands(rows("train")) & brands(rows("val"))


def test_every_answer_has_the_safety_line():
    assert all("डॉक्टर या फ़ार्मासिस्ट" in r["completion"] for r in rows("train") + rows("val"))


def test_bills_never_invent_a_dose():
    for r in rows("train"):
        if r["style"] == "bill" and "महीने की बचत" in r["completion"]:
            assert "बिल में खुराक नहीं लिखी" in r["completion"]


def test_recommended_generic_is_always_offered_in_the_context():
    for r in rows("train")[:500]:
        for code in re.findall(r"\(कोड (\d+)\)", r["completion"]):
            assert f"Jan Aushadhi #{code}:" in r["prompt"]


def test_total_saving_equals_sum_of_lines():
    for r in rows("train")[:500]:
        lines = [float(x) for x in re.findall(r"महीने की बचत: ₹([\d.]+)", r["completion"])]
        total = re.search(r"कुल मासिक बचत: ₹([\d.]+)", r["completion"])
        if lines:
            assert total and float(total.group(1)) == pytest.approx(sum(lines), abs=0.02)


def test_overcharge_flag_only_when_price_was_paid():
    for r in rows("train"):
        if r["style"] == "prescription":
            assert "ज़्यादा कीमत" not in r["completion"]
