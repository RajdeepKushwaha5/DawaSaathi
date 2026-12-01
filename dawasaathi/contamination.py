"""Train/test contamination check (Huyen, AI Engineering, ch. 4: n-gram overlap).

Checks every evaluation message against every training message:
  - exact duplicate messages
  - shared 13-token sequences (the standard "dirty example" heuristic)
  - shared catalogue brands (our split is by brand, so this must be zero for real brands)

Usage: python -m dawasaathi.contamination
"""

from __future__ import annotations

import json
from pathlib import Path

from .dataset import FAKE_BRANDS

N = 13
USER_MARK = "\n\nUSER:\n"


def message(row: dict) -> str:
    return row.get("message") or row["prompt"].split(USER_MARK, 1)[1]


def ngrams(text: str, n: int = N) -> set[tuple[str, ...]]:
    tokens = text.lower().split()
    return {tuple(tokens[i: i + n]) for i in range(len(tokens) - n + 1)}


def real_brands(row: dict) -> set[str]:
    if "expected" in row:
        names = [e["brand"] for e in row["expected"]]
    else:
        names = [i["brand"] for i in json.loads(row["completion"])["items"]]
    return {n.lower() for n in names if not n.startswith(FAKE_BRANDS)}


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def check(train_paths: list[Path], eval_paths: list[Path]) -> dict:
    train = [r for p in train_paths for r in load(p)]
    train_msgs = {message(r) for r in train}
    train_grams = set().union(*(ngrams(m) for m in train_msgs))
    train_brands = set().union(*(real_brands(r) for r in train))
    report = {}
    for path in eval_paths:
        rows = load(path)
        dup = sum(message(r) in train_msgs for r in rows)
        dirty = sum(bool(ngrams(message(r)) & train_grams) for r in rows)
        shared = set().union(*(real_brands(r) & train_brands for r in rows))
        report[str(path)] = {"examples": len(rows), "exact_duplicates": dup, "dirty_13gram": dirty,
                             "real_brands_shared_with_train": len(shared)}
    return report


def main() -> None:
    data = Path("data")
    train = [data / "train.jsonl", data / "extract3k" / "train.jsonl"]
    evals = [data / "val.jsonl", data / "extract3k" / "val.jsonl", data / "challenge.jsonl"]
    print(json.dumps(check(train, evals), indent=2))


if __name__ == "__main__":
    main()
