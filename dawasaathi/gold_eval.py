"""Held-out realistic prescriptions with gold facts (run-4 style, validation-split brands only).

  val_rx2_clean   150 prescriptions as typed text
  val_rx2_photo   the same 150 as phone photos (handwriting fonts likely), read by PP-OCRv5

Scoring is end-to-end and exact: the reference card is what the engine prints from the gold facts;
a prediction is correct only if the app answers without asking and prints exactly that card.

Usage:
  python -m dawasaathi.gold_eval build
  python -m dawasaathi.gold_eval score PRED.jsonl [...]
"""

from __future__ import annotations

import argparse
import json
import random
from multiprocessing import Pool
from pathlib import Path

from .docs_data import render_photo
from .extract_data import EXTRACT_INSTRUCTION
from .pipeline import parse_extraction, run, run_raw
from .rx_data import generate

GOLD = Path("data/gold/val_rx2.jsonl")
INPUTS = Path("kaggle/eval-inputs")
N = 150


def photo_text(row: dict) -> dict:
    from .ocr import image_text
    image = render_photo(row["message"], "prescription", random.Random(f"val-rx2-{row['id']}-photo"))
    return {**row, "ocr": image_text(image)}


def build(workers: int = 6) -> None:
    rows = generate(N, seed="val-rx2", split="val")
    with Pool(workers) as pool:
        rows = pool.map(photo_text, rows, chunksize=4)
    GOLD.parent.mkdir(parents=True, exist_ok=True)
    GOLD.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for name, key in (("val_rx2_clean", "message"), ("val_rx2_photo", "ocr")):
        (INPUTS / f"{name}_inputs.jsonl").write_text(
            "".join(json.dumps({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + r[key]}, ensure_ascii=False) + "\n"
                    for r in rows), encoding="utf-8")
    print(len(rows), "gold rows ->", GOLD)


def outcome(gold: dict, raw: str, source: str) -> str:
    result = run_raw(raw, source=source)
    if not result.certain:
        return "asked"
    reference = run(parse_extraction(gold["completion"])).text
    return "correct" if result.text == reference else "wrong"


def score(pred: Path) -> dict:
    gold = {r["id"]: r for r in map(json.loads, GOLD.open(encoding="utf-8"))}
    key = "ocr" if "photo" in pred.stem else "message"
    outs = [outcome(gold[p["id"]], p["prediction"], gold[p["id"]][key])
            for p in map(json.loads, pred.open(encoding="utf-8")) if p["id"] in gold]
    return {k: round(100 * outs.count(k) / len(outs), 1) for k in ("correct", "asked", "wrong")} | {"n": len(outs)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("build", "score"))
    parser.add_argument("predictions", nargs="*", type=Path)
    args = parser.parse_args(argv)
    if args.command == "build":
        build()
        return
    for path in args.predictions:
        print(path.name, score(path))


if __name__ == "__main__":
    main()
