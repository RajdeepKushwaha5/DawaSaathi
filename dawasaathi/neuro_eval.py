"""Compare end-to-end and neurosymbolic DawaSaathi on the SAME messages and the SAME scorer.

  inputs : end-to-end reference rows -> extraction prompts (same id, same user message)
  score  : predictions -> answer text -> evaluate.score_example, plus the decision metrics
           answered-correct / abstained / confidently-wrong (per example)

An example is CORRECT when every line passes: right generic, saving within Rs 1, overcharge
flagged if (and only if) overcharged, no decoy named, safety line present. End-to-end models
never abstain, so every wrong answer of theirs is confidently wrong.

Usage:
  python -m dawasaathi.neuro_eval inputs --reference data/val.jsonl --out data/extract/val_e2e_inputs.jsonl --limit 100
  python -m dawasaathi.neuro_eval score  --reference data/val.jsonl --predictions preds/x.jsonl --mode neuro
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluate import OVER_RE, score_example, summarize
from .extract_data import EXTRACT_INSTRUCTION
from .extract_data import FIELDS
from .pipeline import ExtractionError, norm, parse_extraction, run_raw


def user_message(prompt: str) -> str:
    return prompt.split("\n\nUSER:\n", 1)[1]


def example_correct(ref: dict, text: str, s: dict, need_safety: bool = True) -> bool:
    flagged = bool(OVER_RE.search(text))
    over_expected = s["over_lines"] > 0
    return (s["correct_generic"] == s["match_lines"] and s["saving_within_1"] == s["match_lines"]
            and s["false_match"] == 0 and (s["safety_line"] == 1 or not need_safety) and flagged == over_expected)


def decisions(rows: list[tuple[dict, str, bool]]) -> dict:
    """rows: (reference, answer text, abstained?)"""
    n = len(rows)
    correct = abstained = wrong = wrong_facts = 0
    for ref, text, asked in rows:
        s = score_example(ref, text)
        if asked:
            abstained += 1
            continue
        correct += example_correct(ref, text, s)
        wrong += not example_correct(ref, text, s)
        wrong_facts += not example_correct(ref, text, s, need_safety=False)
    pct = lambda k: round(100 * k / n, 1) if n else 0.0  # noqa: E731
    return {"answered_correct_%": pct(correct), "asked_user_%": pct(abstained), "confidently_wrong_%": pct(wrong),
            "confidently_wrong_facts_only_%": pct(wrong_facts)}


def score(reference: Path, predictions: Path, mode: str) -> dict:
    refs = {r["id"]: r for r in map(json.loads, reference.open(encoding="utf-8"))}
    preds = [p for p in map(json.loads, predictions.open(encoding="utf-8")) if p["id"] in refs]
    rows = []
    for p in preds:
        ref = refs[p["id"]]
        if mode == "neuro":
            result = run_raw(p["prediction"])
            rows.append((ref, result.text, not result.certain))
        else:
            rows.append((ref, p["prediction"] or "", False))
    metrics = summarize([score_example(ref, text) for ref, text, _ in rows])
    metrics.update(decisions(rows))
    return metrics


def field_accuracy(gold_path: Path, predictions: Path) -> dict:
    """Reading accuracy against gold JSON: valid output, every item found, every field exact."""
    gold = {r["id"]: json.loads(r["completion"])["items"] for r in map(json.loads, gold_path.open(encoding="utf-8"))}
    preds = [p for p in map(json.loads, predictions.open(encoding="utf-8")) if p["id"] in gold]
    valid = rows_exact = fields_ok = fields_total = 0
    for p in preds:
        truth = gold[p["id"]]
        try:
            got = parse_extraction(p["prediction"])
            valid += 1
        except ExtractionError:
            got = []
        by_brand = {norm(g["brand"]): g for g in got}
        row_ok = len(got) == len(truth)
        for t in truth:
            g = by_brand.get(norm(t["brand"]), {})
            for k in FIELDS:
                ok = (norm(g.get(k) or "") == norm(t[k])) if k == "brand" else _same(g.get(k), t[k])
                fields_ok += ok
                fields_total += 1
                row_ok &= ok
        rows_exact += row_ok
    n = len(preds)
    return {"examples": n, "valid_json_%": round(100 * valid / n, 1), "fields_exact_%": round(100 * fields_ok / fields_total, 1),
            "messages_fully_exact_%": round(100 * rows_exact / n, 1)}


def _same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) < 0.005


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inputs")
    a.add_argument("--reference", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--limit", type=int, default=0)
    b = sub.add_parser("score")
    b.add_argument("--reference", type=Path, required=True)
    b.add_argument("--predictions", type=Path, required=True)
    b.add_argument("--mode", choices=("neuro", "e2e"), required=True)
    f = sub.add_parser("fields")
    f.add_argument("--gold", type=Path, required=True)
    f.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.cmd == "inputs":
        rows = [json.loads(line) for line in args.reference.open(encoding="utf-8")]
        rows = rows[: args.limit] if args.limit else rows
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as handle:
            for r in rows:
                handle.write(json.dumps({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + user_message(r["prompt"])},
                                        ensure_ascii=False) + "\n")
        print(f"{len(rows)} extraction prompts -> {args.out}")
    elif args.cmd == "fields":
        print(json.dumps(field_accuracy(args.gold, args.predictions), indent=2))
    else:
        print(json.dumps(score(args.reference, args.predictions, args.mode), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
