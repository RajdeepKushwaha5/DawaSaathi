"""Run 5 training data: run 4's rows plus the verified ten-language rows.

The language rows are training messages localized by Adaptive Data and kept only if the fact verifier
passes (see lang_data.py); their labels are our original facts. No validation message is used.

Usage: python -m dawasaathi.run5_data
"""

from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from .extract_data import write

RUN4 = Path("data/run4/train.jsonl")
LANG = Path("data/lang/train_verified.jsonl")
VAL = Path("data/val.jsonl")
OUT = Path("data/run5")
SEED = 5
USER_MARK = "\n\nUSER:\n"


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def build(run4: list[dict], lang: list[dict], val: list[dict], seed: int = SEED) -> list[dict]:
    val_ids = {r["id"] for r in val}
    val_messages = {r["prompt"].split(USER_MARK, 1)[1].strip() for r in val}
    for row in lang:
        base_id = row["id"].rsplit("-", 2)[0]
        assert base_id not in val_ids, f"validation message in training: {row['id']}"
        assert row["message"].strip() not in val_messages, f"validation text in training: {row['id']}"
    rows = run4 + lang
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    random.Random(seed).shuffle(rows)
    return rows


def main() -> None:
    rows = build(load(RUN4), load(LANG), load(VAL))
    write(rows, OUT, "train")
    sources = Counter(r.get("source", r.get("style")) for r in rows)
    (OUT / "sources.json").write_text(json.dumps(sources, indent=1), encoding="utf-8")
    print(len(rows), "rows ->", OUT)


if __name__ == "__main__":
    main()
