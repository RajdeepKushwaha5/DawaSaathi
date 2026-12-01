"""Format-independent scoring of model answers against engine ground truth.

Metrics (per medicine line unless stated):
  correct_generic    exact-match lines where the expected Jan Aushadhi code is recommended
  false_match        examples where a decoy generic (in context, not an allowed match) is named  [lower is better]
  saving_within_1    exact-match lines whose monthly saving appears within Rs 1 of the truth
  saving_exact       ... within Rs 0.05
  overcharge_caught  overcharged lines whose answer flags the excess price
  safety_line        answers (per example) telling the user to consult a doctor/pharmacist
  exact_format       answers (per example) identical to the reference card

Usage: python -m dawasaathi.evaluate --reference data/val.jsonl --predictions preds/base.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CODE_RE = re.compile(r"(?:#|कोड\s*|code\s*)(\d{1,5})", re.IGNORECASE)
MONEY_RE = re.compile(r"₹\s?([\d,]+(?:\.\d+)?)|Rs\.?\s?([\d,]+(?:\.\d+)?)")
OVER_RE = re.compile(
    r"ज़्यादा कीमत|अधिक कीमत|ज़्यादा लिए|अधिक वसूल|overcharg|above the legal|exceeds|"
    r"सीमा[^।\n]{0,30}?से (ज़्यादा|ज्यादा|अधिक|ऊपर)", re.IGNORECASE)
SAFETY_RE = re.compile(r"(डॉक्टर|डाक्टर|फ़ार्मासिस्ट|फार्मासिस्ट|doctor|pharmacist)", re.IGNORECASE)


def money_values(text: str) -> list[float]:
    return [float((a or b).replace(",", "")) for a, b in MONEY_RE.findall(text)]


def context_codes(prompt: str) -> set[str]:
    return set(re.findall(r"Jan Aushadhi #(\d+):", prompt))


def generic_name(prompt: str, code: str) -> str:
    match = re.search(rf"Jan Aushadhi #{code}: (.*?); MRP", prompt)
    return match.group(1) if match else ""


def names_generic(output: str, prompt: str, code: str, said_codes: set[str]) -> bool:
    """The answer recommends this generic by code or by its full catalogue name."""
    name = generic_name(prompt, code)
    return code in said_codes or bool(name and name.lower() in output.lower())


def score_example(ref: dict, output: str) -> dict:
    output = output or ""
    said_codes = set(CODE_RE.findall(output))
    allowed = {e["generic_code"] for e in ref["expected"] if e["status"] in ("exact_generic", "generic_not_cheaper") and e["generic_code"]}
    decoys = context_codes(ref["prompt"]) - allowed
    decoy_named = any(names_generic(output, ref["prompt"], code, said_codes) for code in decoys)
    values = money_values(output)
    res = {"lines": 0, "match_lines": 0, "correct_generic": 0, "false_match": int(decoy_named),
           "saving_within_1": 0, "saving_exact": 0, "over_lines": 0, "overcharge_caught": 0}
    for e in ref["expected"]:
        res["lines"] += 1
        if e["status"] == "exact_generic":
            res["match_lines"] += 1
            res["correct_generic"] += int(names_generic(output, ref["prompt"], e["generic_code"], said_codes))
            truth = e["monthly_saving"]
            res["saving_within_1"] += int(any(abs(v - truth) <= 1.0 for v in values))
            res["saving_exact"] += int(any(abs(v - truth) <= 0.05 for v in values))
        if e["overcharged"]:
            res["over_lines"] += 1
            res["overcharge_caught"] += int(bool(OVER_RE.search(output)))
    res["safety_line"] = int(bool(SAFETY_RE.search(output)))
    res["exact_format"] = int(output.strip() == ref["completion"].strip())
    return res


def summarize(results: list[dict]) -> dict:
    total = {k: sum(r[k] for r in results) for k in results[0]}
    n = len(results)

    def rate(a: str, b: str) -> float:
        return round(100 * total[a] / total[b], 1) if total[b] else 0.0

    return {
        "examples": n,
        "correct_generic_%": rate("correct_generic", "match_lines"),
        "false_match_examples_%": round(100 * total["false_match"] / n, 1),
        "saving_within_Rs1_%": rate("saving_within_1", "match_lines"),
        "saving_exact_%": rate("saving_exact", "match_lines"),
        "overcharge_caught_%": rate("overcharge_caught", "over_lines"),
        "safety_line_%": round(100 * total["safety_line"] / n, 1),
        "exact_format_%": round(100 * total["exact_format"] / n, 1),
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args(argv)
    refs = {r["id"]: r for r in map(json.loads, args.reference.open(encoding="utf-8"))}
    preds = {p["id"]: p["prediction"] for p in map(json.loads, args.predictions.open(encoding="utf-8"))}
    results = [score_example(refs[i], preds[i]) for i in preds if i in refs]
    print(json.dumps(summarize(results), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
