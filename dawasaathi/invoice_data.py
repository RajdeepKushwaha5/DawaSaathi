"""Run-6 data: real Indian pharmacy GST invoice layouts, and the real pack notation.

The real-bill test (bills_eval.py) showed two gaps in the earlier synthetic bills:
  1. Pack notation. Indian bills write the pack as "1*10", "1X10", "10'S", "10TAB" = ONE strip of TEN, and
     the number of strips bought in a separate Qty column. The old generator wrote "{pack}x{strips}"
     ("10x1"), which teaches the opposite reading.
  2. Layout. Real invoices are wide GST tables (Qty, Free, Product, Pack, Batch, Exp, MRP, Rate, Amount,
     Disc, Taxable, GST%, Net) with distributor headers and tax summaries full of other numbers.

This module (a) fixes the notation in existing rows (swap_notation) and (b) generates invoices in five
column orders copied from real bills, with real catalogue brands, MRPs and pack sizes from the TRAIN split
only. Labels: brand, pack_size = tablets per strip, strips = Qty (paid quantity, free goods excluded),
amount = the line's final amount (net incl. GST; taxable where that is the only line amount), units = null.

Usage: python -m dawasaathi.invoice_data --n 1500 --out data/invoice
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from .dataset import build_pools, short_name
from .engine import GENERIC_NOT_CHEAPER, MATCH, NO_MATCH, load_catalog
from .extract_data import EXTRACT_INSTRUCTION, empty_fact, write

DISTRIBUTORS = ["GURUKRUPA MEDICAL AGENCIES", "AARCHI DISTRIBUTOR", "SHREE PHARMACY", "RADHAKRISHNA DISTRIBUTORS",
                "SAI MEDICAL AGENCY", "BHAVANI MEDICAL AGENCY", "MAHAVIR PHARMA", "NEW INDIA DRUG HOUSE",
                "KRISHNA MEDICOS", "SANJIVANI DISTRIBUTORS", "JAY AMBE PHARMA", "OM SAI MEDICAL STORES"]
CITIES = ["SURAT", "AHMEDABAD", "INDORE", "JAIPUR", "PUNE", "LUCKNOW", "PATNA", "NAGPUR", "VADODARA", "KANPUR"]
SHOPS = ["HARIKRISHNA MEDICAL STORE", "NEW LIFE CHEMIST", "JAN SEVA MEDICAL", "SAI KRUPA PHARMA"]
MFG = ["UNISO", "MACL", "SUN", "CIPL", "TORRE", "ALKE", "MANK", "ZYDU", "LUPI", "INTA", "GLEN", "ABBO", "MICR"]
OTHER_FORMS = ["INJ", "CREAM 20GM", "SYP 100ML", "GEL 30GM", "LOTION 60ML", "EYE DROP 10ML", "SOAP 75GM"]
GST = 0.12
HEADERS = [
    "Qty. Disc Product HSN Mfg. Pack Exp. BatchNo. MRP Rate Amount Taxable GST% GST Amt. Net Amt.",
    "Sr Comp Product Description Qty FR Batch No. Exp Pack HSN MRP P.T.R. Disc Net Rate Taxable Amt. GST% Amount",
    "SR. LOCN HSNCODE PACK PRODUCT NAME QTY. FREE BATCH EXP. MRP. RATE SCM DIS% GST% AMOUNT",
    "Sr. HSN Code Description of Goods Batch Exp MRP Qty/Fr Rate Dis.% Taxable (%) SGST (%) CGST Amount",
    "Qty Product Pack Batch Exp MRP Amount",
]
TAXABLE_ONLY = 2      # this layout prints the taxable value as its only line amount
NO_PACK = 3           # this layout has no Pack column (as on some real bills)
MIN_PACK = 4


def pack_text(pack: int, rng: random.Random) -> str:
    return rng.choice([f"1*{pack}", f"1X{pack}", f"{pack}'S", f"{pack}TAB", f"1*{pack}TA", f"{pack}", f"1x{pack} TAB",
                       f"S{pack}", f"{pack} TAB"])


def product_text(name: str, form: str, pack: int, rng: random.Random) -> str:
    text = name.upper()
    if rng.random() < 0.15:
        text = text.replace(" ", "-", 1)
    prefix = rng.choice(["GERRY ", "PRISM "]) if rng.random() < 0.1 else ""
    return prefix + text + rng.choice([f" {form}", f" {form}.", f" {form}.[{pack}]", ""])


def m2(x: float) -> str:
    return f"{x:.2f}"


def sample_line(brand, rng: random.Random) -> dict:
    pack = brand.pack_count
    qty = rng.choice([1, 2, 2, 3, 3, 5, 5, 6, 10, 10, 10, 12, 15, 20, 20, 25, 30])
    free = rng.choice([0, 0, 0, 0, 1, 2, 3, 5]) if qty >= 5 else 0
    mrp = round(brand.price_per_unit * pack * rng.uniform(0.95, 1.2), 2)
    rate = round(mrp / (1 + GST) * rng.uniform(0.70, 0.80), 2)
    disc = rng.choice([0.0, 0.0, 2.0, 5.0, 6.0])
    gross = round(rate * qty, 2)
    taxable = round(gross * (1 - disc / 100), 2)
    form = "CAP" if "capsule" in brand.product.form.lower() else "TAB"
    return {"name": short_name(brand.name), "form": form, "pack": pack, "qty": qty, "free": free, "mrp": mrp,
            "rate": rate, "disc": disc, "gross": gross, "taxable": taxable, "net": round(taxable * (1 + GST), 2)}


def row_text(layout: int, ln: dict, sr: int, rng: random.Random) -> str:
    batch = f"{rng.choice('ABCDEGLMNPST')}{rng.choice('ABCDXYZ')}{rng.randint(10000, 999999)}"
    exp = f"{rng.randint(1, 12):02d}/{rng.randint(25, 28)}"
    prod, pk = product_text(ln["name"], ln["form"], ln["pack"], rng), pack_text(ln["pack"], rng)
    if layout == 0:
        free = f" {ln['free']}" if ln["free"] else ""
        return (f"{ln['qty']}{free} {prod} 3004 {rng.choice(MFG)} {pk} {exp} {batch} {m2(ln['mrp'])} {ln['rate']:.4f} "
                f"{m2(ln['gross'])} {m2(ln['taxable'])} 12 {m2(ln['net'] - ln['taxable'])} {m2(ln['net'])}")
    if layout == 1:
        fr = f"{ln['free']}F" if ln["free"] else ""
        net_rate = round(ln["rate"] * (1 - ln["disc"] / 100), 2)
        return (f"{sr} {rng.randint(10, 2000):04d} {rng.choice(MFG)} {prod} {ln['qty']} {fr} {batch} {exp} {pk} 3004 "
                f"{m2(ln['mrp'])} {m2(ln['rate'])} {ln['disc']:.2f} {m2(net_rate)} {m2(ln['taxable'])} 12 {m2(ln['net'])}")
    if layout == TAXABLE_ONLY:
        return (f"{sr} A{rng.randint(100, 300)} 30049099 {ln['pack']}'S {prod} {ln['qty']} {ln['free'] or ''} {batch} {exp} "
                f"{m2(ln['mrp'])} {m2(ln['rate'])} 0.00 {ln['disc']:.2f} 12 {m2(ln['taxable'])}")
    if layout == 3:
        qf = f"{ln['qty']}+{ln['free']}" if ln["free"] else f"{ln['qty']}"
        half = m2((ln["net"] - ln["taxable"]) / 2)
        return (f"{sr} 3004 {prod} {batch} {exp} {m2(ln['mrp'])} {qf} {m2(ln['rate'])} {ln['disc']:.0f} "
                f"{m2(ln['taxable'])} 6.00 {half} 6.00 {half} {m2(ln['net'])}")
    return f"{ln['qty']} {prod} {pk} {batch} {exp} {m2(ln['mrp'])} {m2(ln['net'])}"


def label(ln: dict, layout: int) -> dict:
    amount = ln["taxable"] if layout == TAXABLE_ONLY else ln["net"]
    pack = None if layout == NO_PACK else ln["pack"]        # never label a pack the bill does not print
    return {**empty_fact(ln["name"]), "pack_size": pack, "strips": ln["qty"], "amount": amount}


def other_row(rng: random.Random) -> tuple[str, dict]:
    name = f"{rng.choice(['KOZI', 'DERMA', 'NEO', 'ZY', 'CUTI', 'HEXI'])}{rng.choice(['LITE', 'FRESH', 'COF', 'GLOW'])}"
    net = round(rng.uniform(80, 2500), 2)
    text = f"{rng.randint(1, 10)} {name} {rng.choice(OTHER_FORMS)} {rng.choice(MFG)} {m2(net * 1.3)} {m2(net)}"
    return text, {**empty_fact(name.title()), "amount": net}


def invoice(lines: list[dict], rng: random.Random) -> tuple[str, list[dict]]:
    layout = rng.randrange(len(HEADERS))
    city = rng.choice(CITIES)
    head = [f"{rng.choice(DISTRIBUTORS)} TAX INVOICE",
            f"{rng.randint(1, 600)}, DAWA BAZAAR, {city} Ph. {rng.randint(2000000, 2999999)} Inv. No.:{rng.randint(1000, 99999)}",
            f"D.L. No.: 20B-{rng.randint(10000, 199999)}, 21B-{rng.randint(10000, 199999)} "
            f"Date:{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/202{rng.randint(1, 6)}",
            f"To, {rng.choice(SHOPS)}, {city}"]
    rows, facts = [HEADERS[layout]], []
    other_at = rng.randrange(len(lines) + 1) if rng.random() < 0.3 else -1
    for sr, ln in enumerate(lines, 1):
        if sr - 1 == other_at:
            text, fact = other_row(rng)
            rows.append(text)
            facts.append(fact)
        rows.append(row_text(layout, ln, sr, rng))
        facts.append(label(ln, layout))
    if other_at == len(lines):
        text, fact = other_row(rng)
        rows.append(text)
        facts.append(fact)
    taxable = sum(ln["taxable"] for ln in lines)
    tail = [f"Total Item:{len(facts)} Total Qty.:{sum(ln['qty'] + ln['free'] for ln in lines)}",
            f"GST 12% {m2(taxable)} CGST {m2(taxable * 0.06)} SGST {m2(taxable * 0.06)}",
            f"NET AMOUNT : {round(taxable * 1.12):.2f}"]
    return "\n".join(head[: rng.randint(1, 4)] + rows + tail[: rng.randint(1, 3)]), facts


def generate(n: int, seed: int = 6) -> list[dict]:
    pools = build_pools(load_catalog(), "train")
    brands = [b for key in (MATCH, NO_MATCH, GENERIC_NOT_CHEAPER) for b in pools.get(key, []) if b.pack_count >= MIN_PACK]
    rng = random.Random(f"invoice-{seed}")
    rows = []
    while len(rows) < n:
        lines = [sample_line(rng.choice(brands), rng) for _ in range(rng.choice([1, 1, 2, 2, 3, 4, 5]))]
        message, facts = invoice(lines, rng)
        rows.append({"id": f"inv-{len(rows):05d}", "split": "train", "style": "bill", "message": message,
                     "prompt": EXTRACT_INSTRUCTION + message,
                     "completion": json.dumps({"items": facts}, ensure_ascii=False)})
    return rows


NOTATION = re.compile(r"(?<![\d.])(\d+)\s*([xX×*])\s*(\d+)(?![\d.])")


def swap_notation(row: dict) -> dict | None:
    """Old rows wrote "{pack}x{strips}" ("10x1"); real bills write "{strips}x{pack}" ("1x10").
    Rewrite the text where the pair matches an item's (pack_size, strips); labels are unchanged.
    Returns None when the row has nothing to fix."""
    items = json.loads(row["completion"])["items"]
    pairs = {(str(i["pack_size"]), str(i["strips"])) for i in items
             if i.get("pack_size") and i.get("strips") and i["pack_size"] != i["strips"]}
    if not pairs:
        return None

    def fix(text: str) -> str:
        return NOTATION.sub(lambda m: f"{m.group(3)}{m.group(2)}{m.group(1)}"
                            if (m.group(1), m.group(3)) in pairs else m.group(0), text)

    message = fix(row["message"])
    if message == row["message"]:
        return None
    return {**row, "message": message, "prompt": row["prompt"].replace(row["message"], message)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=1500)
    parser.add_argument("--out", type=Path, default=Path("data/invoice"))
    args = parser.parse_args(argv)
    rows = generate(args.n)
    write(rows, args.out, "clean")
    print(len(rows), "invoices ->", args.out)


if __name__ == "__main__":
    main()
