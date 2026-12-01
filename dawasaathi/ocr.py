"""Turn a bill photo or PDF into plain text for the reader.

The same functions build the run-3 training data and serve the demo, so the reader is trained on
exactly the kind of text it will see from a real upload.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

LINE_TOLERANCE = 0.5   # boxes whose centres differ by less than half a text height share a line


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def group_lines(boxes: list[tuple[list, str]]) -> str:
    """OCR boxes -> reading-order text: cluster by vertical centre, then sort each line left to right."""
    spans = []
    for box, text in boxes:
        ys = [p[1] for p in box]
        spans.append((sum(ys) / len(ys), min(p[0] for p in box), max(ys) - min(ys), text))
    lines: list[dict] = []
    for y, x, h, text in sorted(spans):
        if lines and abs(y - lines[-1]["y"]) < LINE_TOLERANCE * max(h, lines[-1]["h"]):
            lines[-1]["parts"].append((x, text))
        else:
            lines.append({"y": y, "h": h, "parts": [(x, text)]})
    return "\n".join(" ".join(t for _, t in sorted(line["parts"])) for line in lines)


def image_text(image: Image.Image) -> str:
    result, _ = engine()(np.asarray(image.convert("RGB")))
    return group_lines([(box, text) for box, text, _score in result or []])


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
