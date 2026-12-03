import json

from dawasaathi.adaptive_verify import numbers, verified

LABEL = json.dumps({"items": [{"brand": "Telma 40", "pack_size": 15, "strips": 1, "units": None, "amount": 123.0,
                               "doses_per_day": 2}]})
ORIGINAL = "Telma 40 din me 2 baar, 15 goli ka patta Rs 123 ka"


def test_rephrase_with_same_facts_is_kept():
    assert verified(ORIGINAL, LABEL, "Main Telma 40 leta hu, din me 2 baar; 15 goli wala patta 123 rupay ka")[0]


def test_changed_price_is_rejected():
    assert verified(ORIGINAL, LABEL, "Telma 40 din me 2 baar, 15 goli ka patta Rs 132 ka") == (False, "numbers changed")


def test_dropped_dose_is_rejected():
    assert not verified(ORIGINAL, LABEL, "Telma 40, 15 goli ka patta Rs 123 ka")[0]


def test_renamed_brand_is_rejected():
    assert verified(ORIGINAL, LABEL, "Telmikind 40 din me 2 baar, 15 goli ka patta Rs 123 ka") == (False, "brand lost")


def test_hindi_localisation_with_transliterated_brand_is_kept():
    assert verified(ORIGINAL, LABEL, "मैं टेल्मा 40 दिन में 2 बार लेता हूँ, 15 गोली का पत्ता ₹123 का")[0]


def test_spoken_and_devanagari_numbers_are_normalised():
    assert numbers("telma chalis, ४० गोली, do baar") == frozenset({40.0, 2.0})


def test_unchanged_text_is_not_counted_as_new_data():
    assert verified(ORIGINAL, LABEL, ORIGINAL) == (False, "unchanged")
