"""Real-world test: real Indian pharmacy invoices (printed, scanned or photographed), hand-labelled.

Images: Kaggle "Medical Bills Dataset" (dhruvasingh; Roboflow "docparse", CC BY 4.0).
  dev      33 invoices from the dataset's test split. Run 5's failures on these motivated run 6's invoice
           data, so they are a development set.
  holdout  33 invoices from the dataset's validation split, labelled after run 6's data was built and never
           used to design anything. Same chemist and distributors as dev (different invoices).
They are distributor -> chemist invoices from Surat with GST columns, free quantities and several amount
columns, read by the deployed path: image -> PP-OCRv5 -> reader -> checks -> engine.
Labels (data/real/bills_labels.jsonl) were written from the images, not from the OCR text. Only tablet
and capsule lines are required (what DawaSaathi checks); injections, creams, syrups and the like are
"optional": reading them is not required and not counted as invented. Bills with no tablet or capsule
line (27 of the 60) are not in the test.

A medicine line is right when the brand matches, the quantity matches (strips == qty, or units ==
qty x pack) and the amount is one of the line amounts printed on the bill (gross, taxable or net).

Outcome per bill (the same three as every other test):
  correct            answered without asking; every medicine line right; nothing invented
  asked              the app asked the user to confirm something
  confidently wrong  answered without asking, but a line is missing, wrong or invented

Usage:
  python -m dawasaathi.bills_eval inputs                      # writes kaggle/eval-inputs/real_bills_inputs.jsonl
  python -m dawasaathi.bills_eval score PRED.jsonl [PRED.jsonl ...]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .extract_data import EXTRACT_INSTRUCTION
from .pipeline import ExtractionError, fold, parse_extraction, run_raw
from .real_eval import same_medicine

SETS = {   # name: (labels, OCR text, Kaggle inputs). ids never overlap ("bill-" vs "hold-")
    "dev": (Path("data/real/bills_labels.jsonl"), Path("data/real/bills_ocr_v5.json"),
            Path("kaggle/eval-inputs/real_bills_inputs.jsonl")),
    "holdout": (Path("data/real/bills_holdout_labels.jsonl"), Path("data/real/bills_holdout_ocr_v5.json"),
                Path("kaggle/eval-inputs/real_bills_holdout_inputs.jsonl")),
    "blind": (Path("data/real/bills_blind_labels.jsonl"), Path("data/real/bills_blind_ocr_v5.json"),
              Path("kaggle/eval-inputs/real_bills_blind_inputs.jsonl")),
}
AMOUNT_TOLERANCE = 0.5
# Optional (non-tablet) products are labelled with their form ("Megaheal cream"); bills print a size or strength
# instead ("MEGAHEAL 15 GM CRM"). Reading such a product is not an invention, so compare on the brand words.
FORM_WORDS = re.compile(r"\b(cream|crm|injection|inj|syrup|syp|solution|lotion|gel|tube|powder|pow|sachet|liquid|"
                        r"spray|drops?|suppository|shampoo|soap|ointment|oint|water|gripe|nasal)\b", re.IGNORECASE)


def is_optional(optional_name: str, read: str) -> bool:
    brand = FORM_WORDS.sub(" ", optional_name).split()
    head = fold(" ".join(brand[:2])) if brand else ""
    return same_medicine(optional_name, read) or (len(head) >= 4 and fold(read).startswith(head))


def line_ok(gold: dict, item: dict) -> bool:
    qty, pack = gold["qty"], gold["pack"]
    qty_ok = item.get("strips") == qty or (pack is not None and item.get("units") == qty * pack)
    amounts = gold["amounts"]
    amount_ok = amounts is None or (item.get("amount") is not None
                                    and any(abs(item["amount"] - a) <= AMOUNT_TOLERANCE for a in amounts))
    return qty_ok and amount_ok


def score_one(label: dict, raw: str, source: str) -> dict:
    result = run_raw(raw, source=source)
    try:
        items = parse_extraction(raw)
    except ExtractionError:
        items = []
    found, right, used, per_line = 0, 0, set(), []
    for gold in label["required"]:
        hit = next((k for k, item in enumerate(items)
                    if k not in used and same_medicine(gold["brand"], item["brand"] or "")), None)
        if hit is None:
            per_line.append(False)
            continue
        used.add(hit)
        found += 1
        per_line.append(line_ok(gold, items[hit]))
        right += per_line[-1]
    invented = [item["brand"] for k, item in enumerate(items) if k not in used
                and not any(is_optional(o, item["brand"] or "") for o in label["optional"])]
    perfect = right == len(label["required"]) and not invented
    outcome = "asked" if not result.certain else ("correct" if perfect else "wrong")
    return {"id": label["id"], "outcome": outcome, "required": len(label["required"]), "found": found,
            "line_ok": right, "lines": per_line, "invented": invented, "asks": list(result.confirmations)}


def inputs() -> None:
    for labels_path, ocr_path, inputs_path in SETS.values():
        texts = {o["id"]: o["ocr"] for o in json.loads(ocr_path.read_text(encoding="utf-8"))}
        rows = [json.loads(line) for line in labels_path.open(encoding="utf-8")]
        inputs_path.write_text("".join(json.dumps({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + texts[r["id"]]},
                                                  ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(f"{len(rows)} -> {inputs_path}")


def score(pred_path: Path) -> dict:
    labels, texts = {}, {}
    for labels_path, ocr_path, _ in SETS.values():
        if not labels_path.exists():   # a set that has not been labelled yet
            continue
        labels.update({r["id"]: r for r in map(json.loads, labels_path.open(encoding="utf-8"))})
        texts.update({o["id"]: o["ocr"] for o in json.loads(ocr_path.read_text(encoding="utf-8"))})
    rows = [score_one(labels[p["id"]], p["prediction"], texts[p["id"]])
            for p in map(json.loads, pred_path.open(encoding="utf-8")) if p["id"] in labels]
    summary = {"bills": len(rows), **{k: sum(r["outcome"] == k for r in rows) for k in ("correct", "asked", "wrong")},
               "lines": sum(r["required"] for r in rows), "lines_found": sum(r["found"] for r in rows),
               "lines_right": sum(r["line_ok"] for r in rows), "invented": sum(len(r["invented"]) for r in rows)}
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
            print(f"   {r['id']}: {r['outcome']:7} found {r['found']}/{r['required']} right {r['line_ok']} "
                  f"invented {r['invented']} asks {r['asks'][:2]}")


if __name__ == "__main__":
    main()
