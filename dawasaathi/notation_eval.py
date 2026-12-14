"""Real-notation versions of the synthetic test sets.

The synthetic validation bills were made by the same generator as the old training data, so they write the pack
as "{pack}x{strips}" ("Toxilin 10x2 Rs.204" = 2 strips of 10). Real Indian bills write it the other way round
("2x10"; "1*10" is one strip of ten). Run 6 learned the real convention from real invoice layouts, so on the old
notation it is scored wrong for reading the bill the way a pharmacy prints it.

This module rewrites only those pairs, in every version of an affected message (clean, typo, PDF text, photo
OCR, localized), with the labels unchanged, and scores every model on both versions. It reports both; neither
version is hidden.

Usage:
  python -m dawasaathi.notation_eval inputs     # writes kaggle/eval-inputs/<set>_rn_inputs.jsonl (changed rows only)
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

VAL = Path("data/val.jsonl")
INPUTS = Path("kaggle/eval-inputs")
SETS = ("val300", "val300_noisy", "val_pdf", "val_photo_v5", "val_photo_b_v5", "val_lang")
OLD = re.compile(r"(?<![\d.])(\d+)x(\d+) Rs\.")          # how the old generator wrote "{pack}x{strips}"
PAIR = re.compile(r"(?<![\d.])(\d+)\s*([xX×*])\s*(\d+)(?![\d.])")
USER_MARK = "\n\nUSER:\n"


def old_pairs(message: str) -> set[tuple[str, str]]:
    return {(a, b) for a, b in OLD.findall(message) if a != b}


def swap(text: str, pairs: set[tuple[str, str]]) -> str:
    def fix(m: re.Match) -> str:
        a, sep, b = m.group(1), m.group(2), m.group(3)
        return f"{b}{sep}{a}" if (a, b) in pairs else m.group(0)
    return PAIR.sub(fix, text)


def base_id(row_id: str) -> str:
    return row_id.split("@", 1)[0]


def build() -> dict[str, int]:
    pairs = {r["id"]: old_pairs(r["prompt"].rsplit(USER_MARK, 1)[1])
             for r in map(json.loads, VAL.open(encoding="utf-8"))}
    counts = {}
    for name in SETS:
        changed = []
        for line in (INPUTS / f"{name}_inputs.jsonl").open(encoding="utf-8"):
            row = json.loads(line)
            p = pairs.get(base_id(row["id"]), set())
            head, sep, user = row["prompt"].rpartition(USER_MARK)
            new_user = swap(user, p) if p else user
            if new_user != user:
                changed.append({"id": row["id"], "prompt": head + sep + new_user})
        (INPUTS / f"{name}_rn_inputs.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in changed), encoding="utf-8")
        counts[name] = len(changed)
    return counts


def merge(full: Path, rn: Path, out: Path) -> Path:
    """Predictions on the real-notation set = the full set's, with the changed rows replaced."""
    replaced = {json.loads(line)["id"]: line for line in rn.open(encoding="utf-8")}
    lines = [replaced.get(json.loads(line)["id"], line) for line in full.open(encoding="utf-8")]
    out.write_text("".join(x if x.endswith("\n") else x + "\n" for x in lines), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("inputs",))
    parser.parse_args(argv)
    print(build())


if __name__ == "__main__":
    main()
