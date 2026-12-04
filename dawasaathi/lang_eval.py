"""Score readers on the ten-language test (validation messages localized by Adaptive Data, then verified).

Each test id is "<val id>@<lang>-<variant>", so the original reference answer scores it exactly. The
grounding check uses the localized message the model actually read.

Usage: python -m dawasaathi.lang_eval PRED.jsonl [PRED.jsonl ...]
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .pipeline import run_raw
from .report import OUTCOMES, outcome

VAL = Path("data/val.jsonl")
INPUTS = Path("kaggle/eval-inputs/val_lang_inputs.jsonl")
USER_MARK = "\n\nUSER:\n"


def split_id(test_id: str) -> tuple[str, str, str]:
    base, tag = test_id.split("@", 1)
    lang, variant = tag.split("-", 1)
    return base, lang, variant


def score(pred_path: Path, refs: dict, sources: dict) -> dict[str, str]:
    result = {}
    for p in map(json.loads, pred_path.open(encoding="utf-8")):
        base, _, _ = split_id(p["id"])
        r = run_raw(p["prediction"], source=sources.get(p["id"]))
        result[p["id"]] = outcome(refs[base], r.text, not r.certain)
    return result


def table(outs: dict[str, str]) -> dict:
    groups = defaultdict(list)
    for test_id, o in outs.items():
        _, lang, variant = split_id(test_id)
        groups["all"].append(o)
        groups[lang].append(o)
        groups[f"variant:{variant}"].append(o)
    return {g: {"n": len(v), **{k: round(100 * Counter(v)[k] / len(v), 1) for k in OUTCOMES}} for g, v in sorted(groups.items())}


def main(argv: list[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    refs = {r["id"]: r for r in map(json.loads, VAL.open(encoding="utf-8"))}
    sources = {r["id"]: r["prompt"].rsplit(USER_MARK, 1)[1] for r in map(json.loads, INPUTS.open(encoding="utf-8"))}
    results = {Path(p).stem: table(score(Path(p), refs, sources)) for p in (argv or sys.argv[1:])}
    print(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
