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


def test_bengali_localisation_with_english_brand_and_bengali_digits_is_kept():
    bengali = "টেলমা নয়, Telma 40 দিনে ২ বার, ১৫ টি ট্যাবলেটের পাতা ১২৩ টাকা"
    assert verified(ORIGINAL, LABEL, bengali, "bn-Beng-IN")[0]


def test_bengali_letters_inside_a_hindi_row_are_rejected():
    assert verified(ORIGINAL, LABEL, "Telma 40 दिन में 2 बार, 15 গোলী का पत्ता ₹123 का", "hi-Deva-IN") == (False, "mixed script")


def test_tamil_row_with_a_changed_price_is_rejected():
    assert verified(ORIGINAL, LABEL, "Telma 40 ஒரு நாளைக்கு 2 முறை, 15 மாத்திரை அட்டை ₹132", "ta-Taml-IN") == (False, "numbers changed")


def test_dose_written_as_a_tamil_word_counts_as_the_number():
    tamil = "Telma 40 தினமும் இரண்டு முறை, 15 மாத்திரை அட்டை ₹123"
    assert verified(ORIGINAL, LABEL, tamil, "ta-Taml-IN")[0]


def test_shared_danda_is_not_mixed_script():
    punjabi = "Telma 40 ਦਿਨ ਵਿੱਚ 2 ਵਾਰ, 15 ਗੋਲੀਆਂ ਦੀ ਪੱਤੀ ₹123 ਦੀ।"
    assert verified(ORIGINAL, LABEL, punjabi, "pa-Guru-IN")[0]


def test_translation_returned_in_the_wrong_language_is_rejected():
    assert verified(ORIGINAL, LABEL, "मैं Telma 40 दिन में 2 बार लेता हूँ, 15 गोली ₹123", "bn-Beng-IN") == (False, "wrong language")
