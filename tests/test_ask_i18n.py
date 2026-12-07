"""The questions the app asks follow the card language; Hindi stays exactly as before."""

import re

import pytest

from dawasaathi.ask_i18n import ASK
from dawasaathi.card_i18n import NAMES
from dawasaathi.pipeline import run

PLACEHOLDER = re.compile(r"\{(\w+)\}")
TELMA = {"brand": "Telma 40", "pack_size": 15, "strips": 1, "units": None, "amount": 123.0, "doses_per_day": 1}


def test_every_card_language_has_every_question():
    assert set(ASK) == set(NAMES)
    for lang, strings in ASK.items():
        assert set(strings) == set(ASK["hi"]), lang


@pytest.mark.parametrize("lang", sorted(NAMES))
def test_placeholders_match_hindi(lang):
    for key, text in ASK[lang].items():
        assert set(PLACEHOLDER.findall(text)) == set(PLACEHOLDER.findall(ASK["hi"][key])), (lang, key)


def test_hindi_questions_unchanged():
    result = run([{**TELMA, "brand": "Telmaa 40"}], source="Telmaa 40 15 goli 123")
    assert result.confirmations[0] == 'क्या आपकी दवा "Telma 40 Tablet" है? (बिल पर लिखा: Telmaa 40)'
    empty = run([])
    assert empty.text == "कोई दवा नहीं मिली। बिल या पर्चे की साफ़ फ़ोटो भेजें, या दवा का नाम लिखें।"
    assert empty.confirmations == ("कोई दवा नहीं मिली",)


def test_questions_follow_the_language():
    tamil = run([{**TELMA, "brand": "Telmaa 40"}], source="Telmaa 40 15 goli 123", lang="ta")
    assert tamil.confirmations[0] == 'உங்கள் மருந்து "Telma 40 Tablet" தானா? (பில்லில் எழுதியது: Telmaa 40)'
    english = run([{**TELMA, "doses_per_day": None}], source="Tab Telma 40 SOS", lang="en")
    assert english.confirmations[-1].startswith("Telma 40: the prescription says 'SOS'")
    assert run([], lang="en").text.startswith("No medicine found.")


def test_language_does_not_change_the_facts():
    hindi = run([{**TELMA, "brand": "Telmaa 40"}], source="Telmaa 40 15 goli 123")
    urdu = run([{**TELMA, "brand": "Telmaa 40"}], source="Telmaa 40 15 goli 123", lang="ur")
    assert hindi.facts == urdu.facts and hindi.text == urdu.text
    assert len(hindi.confirmations) == len(urdu.confirmations)
