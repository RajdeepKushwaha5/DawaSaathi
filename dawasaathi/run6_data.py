"""Run 6 training data: run 5's rows with the real pack notation, plus real-layout GST invoices.

Why: on 33 real pharmacy invoices (bills_eval.py, development set) run 5 found the medicines but misread
quantities, because the old synthetic bills wrote "{pack}x{strips}" ("10x1") where real bills write
"1*10" (one strip of ten) and put the strips bought in a Qty column. Run 6:
  1. rewrites the 557 affected run-5 rows to the real notation (swap_notation; labels unchanged), and
  2. adds 1,500 invoices in real column layouts (invoice_data.py), each used once as a phone-photo OCR
     read (PP-OCRv5, as the demo), a clean text, a typo version or a PDF text layer. A photo or PDF row is
     kept only if every labelled number is still in the text (same label-safety rule as run 3).
Brands come from the training split only; no validation or real-bill text is used.

Usage: python -m dawasaathi.run6_data [--workers 4]
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from .docs_data import variant
from .extract_data import write
from .invoice_data import generate, swap_notation

RUN5 = Path("data/run5/train.jsonl")
OUT = Path("data/run6")
SEED = "run6"
N_INVOICES = 1500
KINDS = {"photo": 0.45, "clean": 0.25, "typo": 0.15, "pdf": 0.15}


def kind_for(rng: random.Random) -> str:
    roll, edge = rng.random(), 0.0
    for kind, share in KINDS.items():
        edge += share
        if roll < edge:
            return kind
    return "clean"


def fix_notation(rows: list[dict]) -> tuple[list[dict], int]:
    out, fixed = [], 0
    for row in rows:
        new = swap_notation(row)
        out.append(new or row)
        fixed += new is not None
    return out, fixed


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    run5 = [json.loads(line) for line in RUN5.open(encoding="utf-8")]
    base, fixed = fix_notation(run5)
    rng = random.Random(SEED)
    tasks = [(row, kind_for(rng), SEED, "v5-en") for row in generate(N_INVOICES)]
    with Pool(args.workers) as pool:
        invoices = pool.map(variant, tasks, chunksize=8)
    invoices = [{**r, "source": f"invoice:{r['source']}"} for r in invoices]
    rows = base + invoices
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    random.Random(6).shuffle(rows)
    write(rows, OUT, "train")
    sources = Counter(r.get("source", r.get("style")) for r in rows)
    sources["notation_fixed (subset of run-5 rows)"] = fixed
    (OUT / "sources.json").write_text(json.dumps(dict(sources.most_common()), indent=1), encoding="utf-8")
    print(len(rows), "rows ->", OUT, "| notation fixed in", fixed, "| invoices", Counter(r["source"] for r in invoices))


if __name__ == "__main__":
    main()
