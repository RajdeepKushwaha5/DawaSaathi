import json
import random

from dawasaathi.docs_data import brand_visible, choose_kind, facts_visible, render_pdf, pdf_bytes_text, render_photo
from dawasaathi.ocr import group_lines


def box(x: float, y: float, w: float = 50, h: float = 20) -> list:
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def test_group_lines_restores_reading_order():
    boxes = [(box(200, 2), "Rs 600"), (box(10, 0), "CEFTIEL 500"), (box(10, 40), "Total 600")]
    assert group_lines(boxes) == "CEFTIEL 500 Rs 600\nTotal 600"


def test_facts_visible_keeps_a_row_whose_numbers_survive_ocr():
    completion = json.dumps({"items": [{"brand": "Ateros 10mg", "pack_size": 10, "strips": 3, "units": None,
                                        "amount": 630.16, "doses_per_day": None}]})
    assert facts_visible(completion, "ATER0S10MG10x3Rs.630.16")


def test_facts_visible_rejects_a_row_whose_price_was_misread():
    completion = json.dumps({"items": [{"brand": "Ateros 10mg", "pack_size": 10, "strips": 3, "units": None,
                                        "amount": 630.16, "doses_per_day": None}]})
    assert not facts_visible(completion, "ATER0S10MG10x3Rs.680.16")


def test_brand_visible_rejects_a_brand_ocr_destroyed():
    assert brand_visible("Telmifide H 40mg", "TelmifideH40mg/12.5mg")
    assert not brand_visible("Telmifide H 40mg", "Tx 4 12.5")


def test_choose_kind_keeps_voice_notes_off_photo_and_pdf():
    rng = random.Random(0)
    kinds = {choose_kind("hindi", rng) for _ in range(500)}
    assert kinds == {"clean", "typo"}


def test_pdf_text_layer_keeps_every_bill_fact():
    message = "CEFTIEL 500MG Tab x 10 ........ Rs 600\nTotal 600"
    text = pdf_bytes_text(render_pdf(message, random.Random(1)))
    assert "CEFTIEL 500MG" in text and "600" in text


def test_render_photo_is_deterministic_per_seed():
    a = render_photo("Dolvex 20 1x10 Rs.380.00", "bill", random.Random(3))
    b = render_photo("Dolvex 20 1x10 Rs.380.00", "bill", random.Random(3))
    assert a.tobytes() == b.tobytes()


def tilted(x: float, y: float, w: float, slope: float, h: float = 20) -> list:
    return [[x, y], [x + w, y + w * slope], [x + w, y + w * slope + h], [x, y + h]]


def test_group_lines_keeps_pieces_of_a_tilted_line_together():   # 4 degree tilt: right half sits 21px lower
    slope = 0.07
    boxes = [(tilted(10, 0, 300, slope), "Tab Keydep 10mg 1-0-0"), (tilted(320, 22.4, 80, slope), "x 30 days"),
             (tilted(10, 40, 300, slope), "Tab Dolo 650 1-1-1")]
    assert group_lines(boxes) == "Tab Keydep 10mg 1-0-0 x 30 days\nTab Dolo 650 1-1-1"
