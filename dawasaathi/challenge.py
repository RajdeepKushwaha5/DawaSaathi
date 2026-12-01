"""Hand-written challenge set: real-world message formats the training generator never produces.

Each case is a messy user message (real bill layout, doctor shorthand, voice-note Hinglish,
Devanagari brand names) plus the facts it states. Labels still come from engine.check(), so
they are exact. Usage: python -m dawasaathi.challenge --out data
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from .dataset import INSTRUCTION, Line, answer, context_block
from .engine import CANNOT_VERIFY, MATCH, Verdict, check, load_catalog

# (brand as listed in the catalogue | None for unknown, units/day, price paid per unit | None, dose stated?)
CASES: list[tuple[str, str, list[tuple]]] = [
    ("bill-gst", "SHREE MEDICAL STORE  GSTIN 09ABCDE1234F1Z5\nItem            Batch   Exp    Qty  Rate   Amt\n"
     "TELMA 40 TAB    TL4521  09/27  15   8.20   123.00\nROSUVAS 10      RV1180  03/28  15   19.47  292.00\n"
     "CGST 2.5% SGST 2.5% incl.   Disc 0.00   NET 415.00",
     [("Telma 40 Tablet", 1, 8.20, False), ("Rosuvas 10 Tablet", 1, 19.47, False)]),
    ("bill-overcharge", "Cash Memo No 4471\nTelma 40 Tab x 15 ........ Rs 450.00\nThank you visit again",
     [("Telma 40 Tablet", 1, 30.00, False)]),
    ("rx-shorthand", "Rx\n1) Tab Glycomet 500 SR  BD x 1 month\n2) Tab Telma 40  OD (morning)\n3) Tab Ecosprin 75  OD after lunch",
     [("Glycomet 500 SR Tablet", 2, None, True), ("Telma 40 Tablet", 1, None, True), ("Ecosprin 75 Tablet", 1, None, True)]),
    ("rx-tds", "Dr. R. Sharma MBBS\nAugmentin 625 Duo  1-1-1 x 5 days\nDolo 650  SOS / TDS",
     [("Augmentin 625 Duo Tablet", 3, None, True), ("Dolo 650 Tablet", 3, None, True)]),
    ("voice-hinglish", "bhaiya mummy ki dawai hai telma chalis subah ek aur raat ko rosuvas das, dono ka patta 15 goli wala, "
     "telma ka 123 aur rosuvas ka 292 rupay lagta hai",
     [("Telma 40 Tablet", 1, 8.20, True), ("Rosuvas 10 Tablet", 1, 19.47, True)]),
    ("voice-devanagari", "पापा रोज़ सुबह-शाम ग्लाइकोमेट 500 SR खाते हैं, 20 गोली का पत्ता 47 रुपये 71 पैसे का आता है",
     [("Glycomet 500 SR Tablet", 2, 2.39, True)]),
    ("unknown-brand", "Medicine list: Zentrocal-D3 tablet daily, Telma 40 one daily (15 tab Rs 123)",
     [(None, 1, None, True), ("Telma 40 Tablet", 1, 8.20, True)]),
    ("pan-ec", "PAN 40 khali pet subah 1, patta 15 ka Rs 155",
     [("PAN 40 Tablet", 1, 10.33, True)]),
    ("thyroid", "Thyronorm 25 mcg roz subah khaali pet, 120 goli ki bottle 194.56 ki",
     [("Thyronorm 25mcg Tablet", 1, 1.62, True)]),
    ("antibiotic-bill", "MEDPLUS BILL 22/11/26\nAzithral 500 Tab 5's  1 strip  132.36\nRound off 0.36  Total 132.00",
     [("Azithral 500 Tablet", 1, 26.47, False)]),
]


def build(seed: int = 11) -> list[dict]:
    catalog = load_catalog()
    by_molecule = defaultdict(list)
    for items in catalog.generics_by_key.values():
        for g in items:
            for i in g.product.ingredients:
                by_molecule[i.molecule].append(g)
    rng = random.Random(seed)
    rows, missing = [], []
    for case_id, message, specs in CASES:
        lines = []
        for brand_name, units, paid, dose_stated in specs:
            if brand_name is None:
                name = "Zentrocal-D3"
                lines.append(Line(None, name, units, 0.0, "paid", 1, Verdict(CANNOT_VERIFY, name)))
                continue
            brand = catalog.brands_by_name.get(brand_name.lower())
            if brand is None:
                missing.append(brand_name)
                continue
            source = "paid" if paid is not None else "listed"
            price = round(paid if paid is not None else brand.price_per_unit, 2)
            verdict = check(brand.product, brand.name, price, units, catalog)
            lines.append(Line(brand, brand.name, units, price, source, 1, verdict, dose_stated=dose_stated))
        prompt = INSTRUCTION + context_block(lines, catalog, by_molecule, rng) + "\n\nUSER:\n" + message
        rows.append({"id": f"challenge-{case_id}", "split": "challenge", "style": case_id, "prompt": prompt,
                     "completion": answer(lines),
                     "expected": [{"brand": l.display_name, "status": l.verdict.status,
                                   "generic_code": l.verdict.generic.drug_code if l.verdict.generic else None,
                                   "monthly_saving": l.verdict.savings.get("monthly_saving") if l.verdict.status == MATCH else None,
                                   "overcharged": bool(l.verdict.overcharged and l.price_source == "paid")} for l in lines]})
    if missing:
        raise SystemExit(f"brands not in catalogue: {missing}")
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args(argv)
    rows = build()
    path = args.out / "challenge.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"challenge: {len(rows)} cases -> {path}")


if __name__ == "__main__":
    main()
