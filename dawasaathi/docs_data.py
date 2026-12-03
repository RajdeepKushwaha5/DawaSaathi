"""Run-3 data: the reader learns to read real photo-OCR and PDF text, not only clean typed text.

Every training message from run 2 is used exactly once, as one of:
  clean   unchanged (keeps run-2 accuracy)
  photo   rendered as a phone photo of a bill/prescription (printed, thermal or handwriting fonts;
          skew, blur, low light, JPEG), then read back with the same OCR the demo uses
  pdf     rendered as a digital pharmacy invoice PDF, then read back from its text layer
  typo    keyboard/OCR typos (any style, including Hinglish and Hindi voice notes)
Labels never change: a variant is kept only if every number in the facts is still printed in the
OCR text and the brand is still recognisable. Otherwise the row falls back to the typo variant,
so the model is never taught to invent a number it cannot see.

Held-out eval sets come from the end-to-end validation messages (brands never seen in training):
  val_photo   every validation bill and prescription as a photo -> OCR
  val_pdf     every validation bill as a PDF invoice -> text layer

Usage: python -m dawasaathi.docs_data          (writes data/extract_docs/ and kaggle/eval-inputs/)
"""

from __future__ import annotations

import argparse
import difflib
import io
import json
import random
import re
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .eval_sets import add_noise
from .extract_data import EXTRACT_INSTRUCTION, write

FONTS = Path("C:/Windows/Fonts")
PRINTED = ["consola.ttf", "cour.ttf", "lucon.ttf", "arial.ttf", "tahoma.ttf", "verdana.ttf",
           "bahnschrift.ttf", "framd.ttf", "times.ttf", "calibri.ttf", "trebuc.ttf"]
HANDWRITTEN = ["segoepr.ttf", "segoesc.ttf", "Inkfree.ttf", "comic.ttf"]
DEVANAGARI = "Nirmala.ttc"
PDF_FONT = "arial.ttf"
MIX = {"bill": {"photo": 0.35, "pdf": 0.12, "typo": 0.15},
       "prescription": {"photo": 0.45, "typo": 0.15},
       "hinglish": {"typo": 0.35}, "hindi": {"typo": 0.35}}
BRAND_MATCH = 0.75      # brand letters still recognisable in the OCR text
USER_MARK = "\n\nUSER:\n"
NUMBER = re.compile(r"\d+(?:\.\d+)?")


# ---------------------------------------------------------------- rendering

def font_for(text: str, style: str, rng: random.Random, size: int) -> ImageFont.FreeTypeFont:
    if re.search(r"[\u0900-\u097F]", text):
        name = DEVANAGARI
    elif style == "prescription" and rng.random() < 0.7:
        name = rng.choice(HANDWRITTEN)
    else:
        name = rng.choice(PRINTED)
    return ImageFont.truetype(str(FONTS / name), size)


def lighting(image: Image.Image, rng: random.Random) -> Image.Image:
    """Uneven phone-photo light: a soft gradient shadow across the paper."""
    w, h = image.size
    shade = Image.linear_gradient("L").resize((w, h)).rotate(rng.choice([0, 90, 180, 270]), expand=False)
    strength = rng.uniform(0.0, 0.35)
    dark = Image.new("L", (w, h), 0)
    return Image.composite(dark, image, shade.point(lambda v: int(v * strength)))


def render_photo(message: str, style: str, rng: random.Random) -> Image.Image:
    size = rng.randint(18, 30)
    font = font_for(message, style, rng, size)
    lines = message.split("\n")
    line_h = int(size * rng.uniform(1.35, 1.8))
    width = int(max(font.getlength(line) for line in lines)) + 2 * rng.randint(20, 60)
    height = line_h * len(lines) + 2 * rng.randint(20, 50)
    paper, ink = rng.randint(200, 250), rng.randint(0, 90)          # faded thermal paper -> low contrast
    image = Image.new("L", (width, height), paper)
    draw = ImageDraw.Draw(image)
    top = (height - line_h * len(lines)) // 2
    for i, line in enumerate(lines):
        draw.text((rng.randint(18, 26), top + i * line_h), line, fill=ink, font=font)
    image = image.rotate(rng.uniform(-4, 4), expand=True, fillcolor=paper - 15, resample=Image.BICUBIC)
    image = lighting(image, rng)
    image = image.filter(ImageFilter.GaussianBlur(rng.uniform(0, 1.3)))
    scale = rng.uniform(0.55, 1.0)                                     # low-resolution phone camera
    small = image.resize((max(1, int(image.width * scale)), max(1, int(image.height * scale))))
    image = small.resize(image.size)
    image = ImageEnhance.Contrast(image).enhance(rng.uniform(0.6, 1.2))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=rng.randint(25, 75))
    return Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")


def columns(line: str) -> list[str]:
    return [c for c in re.split(r"\s{2,}|\s*\.{3,}\s*|\t", line) if c]


def render_pdf(message: str, rng: random.Random) -> bytes:
    """A digital pharmacy invoice: each bill line becomes a table row, as online pharmacies print them."""
    from fpdf import FPDF
    pdf = FPDF(format="A4")
    pdf.add_page()
    pdf.add_font("body", fname=str(FONTS / PDF_FONT))
    pdf.set_font("body", size=rng.choice([9, 10, 11]))
    pdf.cell(0, 8, rng.choice(["TAX INVOICE", "INVOICE", "CASH MEMO", "Bill of Supply"]), new_x="LMARGIN", new_y="NEXT")
    for line in message.split("\n"):
        cells = columns(line)
        widths = [190 / len(cells)] * len(cells) if cells else [190]
        for cell, w in zip(cells or [""], widths):
            pdf.cell(w, 7, cell, border=rng.choice([0, 1]))
        pdf.ln(7)
    return bytes(pdf.output())


def pdf_bytes_text(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


# ---------------------------------------------------------------- label safety

def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def brand_visible(brand: str, text: str) -> bool:
    target, hay = squash(brand), squash(text)
    if not target or target in hay:
        return bool(target)
    n = len(target)
    best = max((difflib.SequenceMatcher(None, target, hay[i:i + n]).ratio()
                for i in range(max(1, len(hay) - n + 1))), default=0.0)
    return best >= BRAND_MATCH


def facts_visible(completion: str, text: str) -> bool:
    numbers = {float(n) for n in NUMBER.findall(text.replace(",", ""))}
    for item in json.loads(completion)["items"]:
        for key in ("pack_size", "strips", "units", "amount"):
            if item.get(key) is not None and float(item[key]) not in numbers:
                return False
        if not brand_visible(item["brand"], text):
            return False
    return True


# ---------------------------------------------------------------- variants

def variant(task: tuple[dict, str, str, str]) -> dict:
    row, kind, seed, ocr_engine = task
    rng = random.Random(f"{seed}-{row['id']}-{kind}")
    message, completion = row["message"], row["completion"]
    if kind == "photo":
        from .ocr import image_text
        text = image_text(render_photo(message, row["style"], rng), ocr_engine)
    elif kind == "pdf":
        text = pdf_bytes_text(render_pdf(message, rng))
    elif kind == "typo":
        text = add_noise(message, rng)
    else:
        text = message
    if kind in ("photo", "pdf") and not facts_visible(completion, text):
        return {**variant((row, "typo", seed, ocr_engine)), "source": f"{kind}->typo"}
    return {**row, "message": text, "prompt": EXTRACT_INSTRUCTION + text, "source": kind}


def choose_kind(style: str, rng: random.Random) -> str:
    roll, edge = rng.random(), 0.0
    for kind, share in MIX.get(style, {}).items():
        edge += share
        if roll < edge:
            return kind
    return "clean"


def build_train(rows: list[dict], seed: str, workers: int, ocr_engine: str = "legacy") -> list[dict]:
    """ocr_engine "legacy" reproduces run 3's data byte for byte; "v5-en" is the OCR the demo uses (run 4)."""
    rng = random.Random(seed)
    tasks = [(r, choose_kind(r["style"], rng), seed, ocr_engine) for r in rows]
    with Pool(workers) as pool:
        return pool.map(variant, tasks, chunksize=8)


def eval_task(task: tuple[str, str, str, str, str, str]) -> dict:
    row_id, message, style, kind, seed, ocr_engine = task
    rng = random.Random(f"{seed}-{row_id}-{kind}")
    if kind == "photo":
        from .ocr import image_text
        image = render_photo(message, style, rng)
        text = image_text(image, ocr_engine)
    else:
        text = pdf_bytes_text(render_pdf(message, rng))
    return {"id": row_id, "prompt": EXTRACT_INSTRUCTION + text, "message": text}


def build_eval(val_path: Path, workers: int, seed: str = "heldout", suffix: str = "",
               ocr_engine: str = "legacy") -> dict[str, list[dict]]:
    """suffix "_b" re-renders the same held-out messages with fresh fonts, blur and light: a set never
    looked at while writing the pipeline's checks, so its numbers are not tuned to the test."""
    refs = [json.loads(line) for line in val_path.open(encoding="utf-8")]
    tasks = {f"val_photo{suffix}": [], f"val_pdf{suffix}": []}
    for r in refs:
        msg = r["prompt"].split(USER_MARK, 1)[1]
        if r["style"] in ("bill", "prescription"):
            tasks[f"val_photo{suffix}"].append((r["id"], msg, r["style"], "photo", seed, ocr_engine))
        if r["style"] == "bill" and not suffix:
            tasks[f"val_pdf{suffix}"].append((r["id"], msg, r["style"], "pdf", seed, ocr_engine))
    with Pool(workers) as pool:
        return {name: pool.map(eval_task, t, chunksize=4) for name, t in tasks.items() if t}


def write_eval(sets: dict[str, list[dict]], out: Path) -> None:
    for name, items in sets.items():
        path = out / f"{name}_inputs.jsonl"
        path.write_text("".join(json.dumps({"id": x["id"], "prompt": x["prompt"]}, ensure_ascii=False) + "\n"
                                for x in items), encoding="utf-8")
        print(f"{name}: {len(items)} -> {path}")


def save_samples(rows: list[dict], out: Path, n: int = 12) -> None:
    """A few rendered photos for the README, model card and video."""
    out.mkdir(parents=True, exist_ok=True)
    for r in [x for x in rows if x["style"] in ("bill", "prescription")][:n]:
        msg = r["prompt"].split(USER_MARK, 1)[1]
        render_photo(msg, r["style"], random.Random(f"heldout-{r['id']}-photo")).save(out / f"{r['id']}.jpg", quality=85)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=Path, default=Path("data/extract3k/train.jsonl"))
    parser.add_argument("--val", type=Path, default=Path("data/val.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/extract_docs"))
    parser.add_argument("--eval-out", type=Path, default=Path("kaggle/eval-inputs"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--fresh-photos", action="store_true", help="only write the untouched val_photo_b set")
    parser.add_argument("--ocr-v5", action="store_true", help="only write val_photo(_b) read with the PP-OCRv5 engine")
    parser.add_argument("--train-ocr", default="legacy", help="OCR for training photos: legacy (run 3) or v5-en (run 4)")
    parser.add_argument("--train-only", action="store_true")
    args = parser.parse_args(argv)
    if args.ocr_v5:
        for seed, suffix in (("heldout", "_v5"), ("fresh-b", "_b_v5")):
            sets = build_eval(args.val, args.workers, seed=seed, suffix=suffix, ocr_engine="v5-en")
            write_eval({k: v for k, v in sets.items() if k.startswith("val_photo")}, args.eval_out)
        return
    if args.fresh_photos:
        write_eval(build_eval(args.val, args.workers, seed="fresh-b", suffix="_b"), args.eval_out)
        return

    rows = [json.loads(line) for line in args.train.open(encoding="utf-8")]
    train = build_train(rows, "run3-docs", args.workers, args.train_ocr)
    write(train, args.out, "train")                              # jsonl keeps "source"; csv is prompt,completion
    (args.out / "sources.json").write_text(json.dumps(Counter(r["source"] for r in train), indent=1))
    print("train sources:", dict(Counter(r["source"] for r in train)))
    if args.train_only:
        return

    write_eval(build_eval(args.val, args.workers), args.eval_out)
    refs =[json.loads(line) for line in args.val.open(encoding="utf-8")]
    save_samples(refs, Path("data/samples"))


if __name__ == "__main__":
    main()
