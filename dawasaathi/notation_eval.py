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
  python -m dawasaathi.notation_eval score      # writes results/real_notation.json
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


# Predictions on the original sets that live outside preds/<tag>/<tag>_<set>.jsonl (older eval runs).
FULL_PREDS = {
    ("base", "val300"): Path("preds/dawasaathi-reader-eval-base-v2/base_val300.jsonl"),
    ("base", "val300_noisy"): Path("preds/dawasaathi-reader-eval-base-v2/base_val300_noisy.jsonl"),
    ("base", "val_pdf"): Path("preds/docs-base/base_val_pdf.jsonl"),
    ("base", "val_lang"): Path("preds/lang_base/base_val_lang.jsonl"),
}


def _sources(*input_files: Path) -> dict[str, str]:
    """The user message each test id showed the model (later files override earlier ones)."""
    out: dict[str, str] = {}
    for f in input_files:
        out |= {r["id"]: r["prompt"].rsplit(USER_MARK, 1)[1] for r in map(json.loads, f.open(encoding="utf-8"))}
    return out


def _percent(outs: dict[str, str]) -> dict:
    from collections import Counter
    c, n = Counter(outs.values()), len(outs)
    return {k: round(100 * c[k] / n, 1) for k in ("correct", "asked", "wrong")} | {"n": n}


def score(models: tuple[str, ...] = ("base", "run5", "run6"), out: Path = Path("results/real_notation.json")) -> dict:
    """correct/asked/wrong % on each set, as originally written and with the real pack notation, per model."""
    from . import lang_eval
    from .report import outcomes
    refs = {r["id"]: r for r in map(json.loads, VAL.open(encoding="utf-8"))}
    table: dict = {}
    for tag in models:
        for name in SETS:
            full = FULL_PREDS.get((tag, name), Path(f"preds/{tag}/{tag}_{name}.jsonl"))
            rn = Path(f"preds/{tag}/{tag}_{name}_rn.jsonl")
            if not (full.exists() and rn.exists()):
                continue
            merged = merge(full, rn, Path(f"preds/{tag}/{tag}_{name}_rnmerged.jsonl"))
            if name == "val_lang":                 # ids are "<val id>@<lang>-<variant>"; grounded on the shown message
                orig_src = _sources(INPUTS / "val_lang_inputs.jsonl")
                rn_src = _sources(INPUTS / "val_lang_inputs.jsonl", INPUTS / "val_lang_rn_inputs.jsonl")
                versions = (("original", lang_eval.score(full, refs, orig_src)),
                            ("real_notation", lang_eval.score(merged, refs, rn_src)))
            else:
                versions = (("original", outcomes(refs, full, "neuro")),
                            ("real_notation", outcomes(refs, merged, "neuro")))
            for version, outs in versions:
                table.setdefault(name, {}).setdefault(tag, {})[version] = _percent(outs)
    out.write_text(json.dumps(table, indent=1), encoding="utf-8")
    return table


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("inputs", "score"))
    args = parser.parse_args(argv)
    print(build() if args.command == "inputs" else json.dumps(score(), indent=1))


if __name__ == "__main__":
    main()
