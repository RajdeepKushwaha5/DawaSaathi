"""Neurosymbolic pipeline: perfect reading must give the exact reference card; doubtful reading must ask."""

import json
from pathlib import Path

import pytest

from dawasaathi.extract_data import generate
from dawasaathi.pipeline import ExtractionError, parse_extraction, run, run_raw

DATA = Path(__file__).resolve().parent.parent / "data"


def item(brand, pack=None, strips=None, units=None, amount=None, dose=None):
    return {"brand": brand, "pack_size": pack, "strips": strips, "units": units, "amount": amount, "doses_per_day": dose}


GOLD = {
    "challenge-bill-gst": [item("Telma 40", units=15, amount=123.0), item("Rosuvas 10", units=15, amount=292.0)],
    "challenge-bill-overcharge": [item("Telma 40", units=15, amount=450.0)],
    "challenge-rx-shorthand": [item("Glycomet 500 SR", dose=2), item("Telma 40", dose=1), item("Ecosprin 75", dose=1)],
    "challenge-rx-tds": [item("Augmentin 625 Duo", dose=3), item("Dolo 650", dose=3)],
    "challenge-voice-hinglish": [item("Telma 40", 15, 1, amount=123.0, dose=1), item("Rosuvas 10", 15, 1, amount=292.0, dose=1)],
    "challenge-voice-devanagari": [item("Glycomet 500 SR", 20, 1, amount=47.71, dose=2)],
    "challenge-unknown-brand": [item("Zentrocal-D3", dose=1), item("Telma 40", units=15, amount=123.0, dose=1)],
    "challenge-pan-ec": [item("PAN 40", 15, 1, amount=155.0, dose=1)],
    "challenge-thyroid": [item("Thyronorm 25mcg", 120, 1, amount=194.56, dose=1)],
    "challenge-antibiotic-bill": [item("Azithral 500", 5, 1, amount=132.36)],
}


@pytest.mark.parametrize("case_id", sorted(GOLD))
def test_perfect_reading_reproduces_reference_card(case_id):
    refs = {r["id"]: r for r in map(json.loads, (DATA / "challenge.jsonl").open(encoding="utf-8"))}
    source = refs[case_id]["prompt"].rsplit("\n\nUSER:\n", 1)[1]
    for result in (run(GOLD[case_id]), run(GOLD[case_id], source=source)):   # source checks never block a correct reading
        assert result.certain
        assert result.text == refs[case_id]["completion"]


@pytest.mark.parametrize("raw", ["", "Telma 40 hai", '{"items": "x"}', '{"items": [{"brand": ""}]}',
                                 '{"items": [{"brand": "Telma 40", "amount": -5}]}',
                                 '{"items": [{"brand": "Telma 40", "units": "15"}]}'])
def test_malformed_extraction_is_rejected(raw):
    with pytest.raises(ExtractionError):
        parse_extraction(raw)


def test_unreadable_output_abstains_instead_of_guessing():
    result = run_raw("sorry I cannot read this")
    assert not result.certain and "दोबारा" in result.text


def test_json_inside_code_fence_is_accepted():
    raw = '```json\n{"items": [{"brand": "Telma 40", "pack_size": null, "strips": null, "units": 15, "amount": 123.0, "doses_per_day": null}]}\n```'
    assert run_raw(raw).certain


def test_unknown_brand_is_reported_not_guessed():
    result = run([item("Zylotab 40", dose=1)])
    assert result.certain and "नहीं मिली" in result.text and "कोड" not in result.text


def test_misspelt_brand_asks_user_to_confirm():
    result = run([item("Telmaa 40", dose=1)])
    assert not result.certain and "Telma 40" in result.confirmations[0]


def test_amount_without_quantity_asks_user():
    result = run([item("Telma 40", amount=123.0)])
    assert not result.certain


def test_implausible_price_asks_user():          # Rs 123 read as the price of ONE tablet
    result = run([item("Telma 40", units=1, amount=123.0)])
    assert not result.certain


def test_missing_dose_is_assumed_and_said():
    result = run([item("Telma 40", units=15, amount=123.0)])
    assert "मानकर" in result.text


def test_no_medicine_asks_for_a_clear_photo():
    assert not run([]).certain


def test_extraction_targets_follow_the_contract():
    rows = generate(400, "val", seed=3)
    for row in rows:
        facts = parse_extraction(row["completion"])
        assert len(facts) == len(json.loads(row["completion"])["items"])
        if row["style"] == "bill":
            assert all(f["doses_per_day"] is None for f in facts)       # bills never state a dose
            assert all(f["amount"] is not None for f in facts)
        if row["style"] == "prescription":
            assert all(f["amount"] is None for f in facts)              # prescriptions carry no price
        if row["style"] in ("bill", "prescription"):
            assert all(f["brand"].lower() in row["message"].lower() for f in facts)


def test_extraction_generation_is_deterministic():
    assert generate(50, "val", seed=3) == generate(50, "val", seed=3)


# ---------------------------------------------------------------- checks against the source text (run 3)

def test_repaired_brand_not_printed_on_the_bill_asks_user():   # bill says Rscefur, model "fixed" it to Rcefur
    bill = "Pharmacy bill:\nRscefur 500mg 10x2 Rs.1980.00"
    result = run([item("Rcefur 500mg", pack=10, strips=2, amount=1980.0)], source=bill)
    assert not result.certain


def test_brand_printed_on_the_bill_is_answered():
    bill = "Pharmacy bill:\nRscefur 500mg 10x2 Rs.1980.00"
    assert run([item("Rscefur 500mg", pack=10, strips=2, amount=1980.0)], source=bill).certain


def test_spoken_strength_counts_as_grounded():
    note = "telma chalis subah ek, patta 15 goli ka 123 rupay"
    assert run([item("Telma 40", pack=15, strips=1, amount=123.0, dose=1)], source=note).certain


def test_ocr_lookalike_brand_resolves_to_catalogue():          # OCR read "Apin" as "Apln"
    assert run([item("Apln 5mg", dose=2)]).facts[0].brand is not None


def test_dose_code_on_the_line_is_read_by_code_not_model():    # model said 2, the slip says 1-1-1
    rx = "Prescription:\nTabSilowel-D1-1-1x30days"
    assert run([item("Silowel-D", dose=2)], source=rx).facts[0].doses_per_day == 3


def test_dose_code_with_long_dashes_and_on_the_next_line():
    rx = "Rx\n- Cap Hepazon 40\n     0—0—1 x 10 days\nTab. Telma 40  1–0–1 x 5 days"
    facts = run([item("Hepazon 40", dose=3), item("Telma 40", dose=1)], source=rx).facts
    assert [f.doses_per_day for f in facts] == [1, 2]


def test_unknown_name_with_no_dose_price_or_quantity_is_asked_not_reported():   # e.g. a letterhead read as a medicine
    assert not run([item("Ultrasonac Gum Treatment")]).certain


def test_unknown_brand_with_a_dose_is_still_reported_as_not_in_data():
    assert run([item("Zylotab 40", dose=1)]).certain


def test_sos_medicine_without_a_fixed_dose_asks_how_often():
    rx = "Dr. R. Sharma MBBS\nDolo 650  SOS / TDS"
    result = run([item("Dolo 650")], source=rx)
    assert not result.certain and "SOS" in result.confirmations[-1]
