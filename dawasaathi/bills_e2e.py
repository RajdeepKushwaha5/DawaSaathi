"""End-to-end test on real invoices: is the final answer the family would see the same as the answer built from the
hand labels?

For each real bill, the rules engine runs twice: on the labelled lines, and on the model's reading (through the same
checks as the app). A medicine line is "answered right" when the model's reading leads to the same verdict as the
label: same medicine (brand resolved to the same catalogue product), same Jan Aushadhi status and generic, and the
same NPPA overcharge flag. The bill-printed amount is ambiguous (gross, taxable or net), so the label verdict is
computed for each printed amount and any of them counts.

Usage: python -m dawasaathi.bills_e2e PRED.jsonl [PRED.jsonl ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .bills_eval import SETS
from .engine import check, load_catalog
from .pipeline import ExtractionError, parse_extraction, resolve_brand, run_raw, to_fact, to_line, unit_price, with_source
from .real_eval import same_medicine


def verdict_key(verdict) -> tuple:
    generic = verdict.generic.product.key if verdict.generic else None
    return verdict.status, generic, verdict.overcharged


def gold_keys(gold: dict, catalog) -> set[tuple] | None:
    """Every verdict the label allows (one per printed amount); None when the engine cannot check this brand."""
    brand, _ = resolve_brand(gold["brand"])
    if brand is None:
        return None
    keys = set()
    for amount in gold["amounts"] or [None]:
        item = {"brand": gold["brand"], "pack_size": gold["pack"], "strips": gold["qty"], "units": None,
                "amount": amount, "doses_per_day": None}
        paid, *_ = unit_price(item, brand)
        paid = paid if paid is not None else round(brand.price_per_unit, 2)
        keys.add((brand.product.key,) + verdict_key(check(brand.product, brand.name, paid, 1, catalog)))
    return keys


def score_bill(label: dict, raw: str, source: str, catalog) -> dict:
    result = run_raw(raw, catalog, source)
    try:
        items = parse_extraction(raw)
    except ExtractionError:
        items = []
    checkable, right, used = 0, 0, set()
    for gold in label["required"]:
        allowed = gold_keys(gold, catalog)
        if allowed is None:
            continue
        checkable += 1
        hit = next((k for k, item in enumerate(items)
                    if k not in used and same_medicine(gold["brand"], item["brand"] or "")), None)
        if hit is None:
            continue
        used.add(hit)
        fact = to_fact(*with_source(items[hit], source))
        if fact.brand is None:
            continue
        right += (fact.brand.product.key,) + verdict_key(to_line(fact, catalog).verdict) in allowed
    return {"id": label["id"], "asked": not result.certain, "checkable": checkable, "right": right,
            "lines": len(label["required"])}


def score(pred_path: Path) -> dict:
    catalog = load_catalog()
    labels, texts = {}, {}
    for labels_path, ocr_path, _ in SETS.values():
        if not labels_path.exists():
            continue
        labels.update({r["id"]: r for r in map(json.loads, labels_path.open(encoding="utf-8"))})
        texts.update({o["id"]: o["ocr"] for o in json.loads(ocr_path.read_text(encoding="utf-8"))})
    rows = [score_bill(labels[p["id"]], p["prediction"], texts[p["id"]], catalog)
            for p in map(json.loads, pred_path.open(encoding="utf-8")) if p["id"] in labels]
    answered = [r for r in rows if not r["asked"]]
    summary = {"bills": len(rows), "lines": sum(r["lines"] for r in rows),
               "lines_engine_can_check": sum(r["checkable"] for r in rows),
               "lines_answered_right": sum(r["right"] for r in rows),
               "bills_answered_without_asking": len(answered),
               "of_those_every_checkable_line_right": sum(r["right"] == r["checkable"] for r in answered)}
    return {"summary": summary, "rows": rows}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("predictions", nargs="+", type=Path)
    for path in parser.parse_args(argv).predictions:
        print(path.name, json.dumps(score(path)["summary"]))


if __name__ == "__main__":
    main()
