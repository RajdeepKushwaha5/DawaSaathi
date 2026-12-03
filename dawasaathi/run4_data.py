"""Run-4 training set, assembled reproducibly from three sources.

  1. run 3's 3,000 messages, with every photo row re-read by PP-OCRv5 (the OCR the demo uses)
  2. 800 new prescriptions in the realistic run-4 style (rx_data.py): 50% photo, 35% clean, 15% typo
  3. the Adaptive Data rows that passed adaptive_verify.py (labels = our original facts, never Adaptive Data's)

Usage: python -m dawasaathi.run4_data          (writes data/run4/train.jsonl, train.csv, sources.json)
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from . import rx_data
from .docs_data import build_train, variant
from .extract_data import write

RX_MIX = (("photo", 0.50), ("clean", 0.35), ("typo", 0.15))


def rx_kind(rng: random.Random) -> str:
    roll, edge = rng.random(), 0.0
    for kind, share in RX_MIX:
        edge += share
        if roll < edge:
            return kind
    return "clean"


def build(run3_rows: list[dict], verified: list[dict], n_rx: int, workers: int) -> list[dict]:
    base = build_train(run3_rows, "run3-docs", workers, "v5-en")
    rng = random.Random("run4-rx2")
    rx_rows = rx_data.generate(n_rx)
    with Pool(workers) as pool:
        rx = pool.map(variant, [(r, rx_kind(rng), "run4-rx2", "v5-en") for r in rx_rows], chunksize=8)
    rx = [{**r, "source": f"rx2:{r['source']}"} for r in rx]
    return base + rx + verified


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run3", type=Path, default=Path("data/extract3k/train.jsonl"))
    parser.add_argument("--verified", type=Path, default=Path("data/adapt4/verified.jsonl"))
    parser.add_argument("--rx", type=int, default=800)
    parser.add_argument("--out", type=Path, default=Path("data/run4"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args(argv)
    run3 = [json.loads(line) for line in args.run3.open(encoding="utf-8")]
    verified = [json.loads(line) for line in args.verified.open(encoding="utf-8")]
    rows = build(run3, verified, args.rx, args.workers)
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    write(rows, args.out, "train")
    sources = Counter(r["source"] for r in rows)
    (args.out / "sources.json").write_text(json.dumps(sources, indent=1), encoding="utf-8")
    print(len(rows), "rows ->", args.out, dict(sources))


if __name__ == "__main__":
    main()
