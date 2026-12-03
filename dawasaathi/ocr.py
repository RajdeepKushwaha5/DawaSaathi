"""Turn a bill photo or PDF into plain text for the reader.

The same functions build the run-3 training data and serve the demo, so the reader is trained on
exactly the kind of text it will see from a real upload.
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

LINE_TOLERANCE = 0.5   # boxes whose centres differ by less than half a text height share a line
DEFAULT_ENGINE = "v5-en"   # PP-OCRv5 detector + English recogniser: keeps spaces, reads numbers best
LEGACY_ENGINE = "legacy"   # rapidocr_onnxruntime 1.2.3 (PP-OCRv3, Chinese recogniser): built run-3 training data


@lru_cache(maxsize=2)
def engine(name: str = DEFAULT_ENGINE):
    if name == LEGACY_ENGINE:
        from rapidocr_onnxruntime import RapidOCR as LegacyOCR
        return LegacyOCR()
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
    return RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Rec.ocr_version": OCRVersion.PPOCRV5,
                            "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                            "Rec.lang_type": LangRec.EN, "Global.log_level": "error"})


def boxes_of(image: Image.Image, name: str) -> list[tuple[list, str]]:
    array = np.asarray(image.convert("RGB"))
    if name == LEGACY_ENGINE:
        result, _ = engine(name)(array)
        return [(box, text) for box, text, _score in result or []]
    result = engine(name)(array)
    return [] if result.boxes is None else list(zip(result.boxes.tolist(), result.txts))


def skew(boxes: list[tuple[list, str]]) -> float:
    """Page tilt in radians: median slope of the top edge of wide text boxes."""
    angles = sorted(math.atan2(b[1][1] - b[0][1], b[1][0] - b[0][0]) for b, _ in boxes
                    if abs(b[1][0] - b[0][0]) > 2 * abs(b[3][1] - b[0][1]))
    return angles[len(angles) // 2] if angles else 0.0


def group_lines(boxes: list[tuple[list, str]], deskew: bool = True) -> str:
    """OCR boxes -> reading-order text. Positions are first rotated by the page tilt, so the pieces of
    one tilted line share a line; then boxes are clustered by vertical centre and read left to right."""
    angle = skew(boxes) if deskew else 0.0
    cos, sin = math.cos(angle), math.sin(angle)
    spans = []
    for box, text in boxes:
        xs = [cos * p[0] + sin * p[1] for p in box]           # rotate by -angle
        ys = [-sin * p[0] + cos * p[1] for p in box]
        spans.append((sum(ys) / len(ys), min(xs), max(ys) - min(ys), text))
    lines: list[dict] = []
    for y, x, h, text in sorted(spans):
        if lines and abs(y - lines[-1]["y"]) < LINE_TOLERANCE * max(h, lines[-1]["h"]):
            lines[-1]["parts"].append((x, text))
        else:
            lines.append({"y": y, "h": h, "parts": [(x, text)]})
    return "\n".join(" ".join(t for _, t in sorted(line["parts"])) for line in lines)


def image_text(image: Image.Image, name: str = DEFAULT_ENGINE) -> str:
    return group_lines(boxes_of(image, name), deskew=name != LEGACY_ENGINE)   # legacy = run-3 data, byte-exact


def pdf_text(path: str | Path) -> str:
    """Text layer of a digital PDF; scanned pages (no text layer) go through OCR."""
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    text = "\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
    if text:
        return text
    import pypdfium2 as pdfium
    pages = pdfium.PdfDocument(str(path))
    return "\n".join(image_text(page.render(scale=2).to_pil()) for page in pages)


def file_text(path: str | Path) -> str:
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        return pdf_text(path)
    return image_text(Image.open(path))
