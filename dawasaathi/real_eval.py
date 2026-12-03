"""Real-world test: 16 real Indian prescriptions (handwritten, phone photos), hand-labelled.

Images: Kaggle "Handwritten Medical Prescriptions Collection" (mehaksingal, MIT). Labels: data/real/.
Each prescription is read by the deployed path: photo -> PP-OCRv5 -> reader -> checks -> engine.

Outcome per prescription (the same three as every other test):
  correct            answered without asking; every required medicine found with the right dose; nothing invented
  asked              the app asked the user to confirm something
  confidently wrong  answered without asking, but a medicine or dose is wrong, missing, or invented
Item level: medicines found, doses right, and medicines invented (not on the prescription).

Usage:
  python -m dawasaathi.real_eval inputs                      # writes kaggle/eval-inputs/real_rx_inputs.jsonl
  python -m dawasaathi.real_eval score PRED.jsonl [PRED.jsonl ...]
"""

from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path

from .extract_data import EXTRACT_INSTRUCTION
from .pipeline import fold, run_raw

LABELS = Path("data/real/prescriptions_labels.jsonl")
OCR = Path("data/real/prescriptions_ocr_v5.json")
INPUTS = Path("kaggle/eval-inputs/real_rx_inputs.jsonl")
NAME_MATCH = 0.75


def same_medicine(gold: str, read: str) -> bool:
    a, b = fold(gold), fold(read)
    if not a or not b:
        return False
    if len(min(a, b, key=len)) >= 4 and (a in b or b in a):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= NAME_MATCH


def score_one(label: dict, raw: str, source: str) -> dict:
    result = run_raw(raw, source=source)
    facts = list(result.facts)
    found, dose_ok, used = 0, 0, set()
    for gold in label["required"]:
        hit = next((k for k, f in enumerate(facts) if k not in used and same_medicine(gold["brand"], f.brand_text)), None)
        if hit is None:
            continue
        used.add(hit)
        found += 1
        fact = facts[hit]
        if gold["doses_per_day"] is None or (fact.dose_stated and fact.doses_per_day == gold["doses_per_day"]):
            dose_ok += 1
    extras = [f for k, f in enumerate(facts) if k not in used]
    invented = [f.brand_text for f in extras if not any(same_medicine(o, f.brand_text) for o in label["optional"])]
    perfect = found == dose_ok == len(label["required"]) and not invented
    outcome = "asked" if not result.certain else ("correct" if perfect else "wrong")
    return {"id": label["id"], "outcome": outcome, "required": len(label["required"]), "found": found,
            "dose_ok": dose_ok, "invented": invented, "asks": list(result.confirmations)}


def inputs() -> None:
    texts = {o["id"]: o["ocr"] for o in json.loads(OCR.read_text(encoding="utf-8"))}
    rows = [json.loads(line) for line in LABELS.open(encoding="utf-8")]
    INPUTS.write_text("".join(json.dumps({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + texts[r["id"]]},
                                         ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} -> {INPUTS}")


def score(pred_path: Path) -> dict:
    labels = {r["id"]: r for r in map(json.loads, LABELS.open(encoding="utf-8"))}
    texts = {o["id"]: o["ocr"] for o in json.loads(OCR.read_text(encoding="utf-8"))}
    rows = [score_one(labels[p["id"]], p["prediction"], texts[p["id"]])
            for p in map(json.loads, pred_path.open(encoding="utf-8")) if p["id"] in labels]
    n = len(rows)
    total = sum(r["required"] for r in rows)
    summary = {"prescriptions": n,
               **{k: sum(r["outcome"] == k for r in rows) for k in ("correct", "asked", "wrong")},
               "medicines": total, "medicines_found": sum(r["found"] for r in rows),
               "doses_right": sum(r["dose_ok"] for r in rows), "invented": sum(len(r["invented"]) for r in rows)}
    return {"summary": summary, "rows": rows}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("inputs", "score"))
    parser.add_argument("predictions", nargs="*", type=Path)
    args = parser.parse_args(argv)
    if args.command == "inputs":
        inputs()
        return
    for path in args.predictions:
        report = score(path)
        print(path.name, json.dumps(report["summary"]))
        for r in report["rows"]:
            print(f"   {r['id']}: {r['outcome']:7} found {r['found']}/{r['required']} dose {r['dose_ok']} invented {r['invented']}")


if __name__ == "__main__":
    main()
