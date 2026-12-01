"""Run-2 data: messy user message -> constrained JSON facts (neurosymbolic extractor).

The model only reads. It never computes prices, savings or matches; pipeline.py does that with
the rules engine. Every target here is the exact set of facts the message states, nulls for
anything not stated (a bill never states a dose, so doses_per_day is null there).

Usage:  python -m dawasaathi.extract_data --train 10000 --val 300 --seed 7 --out data/extract
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from collections import defaultdict
from pathlib import Path

from indic_transliteration import sanscript

from .catalog import BrandItem
from .dataset import FAKE_BRANDS, build_pools, short_name
from .engine import CANNOT_VERIFY, GENERIC_NOT_CHEAPER, MATCH, NO_MATCH, load_catalog

EXTRACT_INSTRUCTION = (
    "You are the reader for DawaSaathi. Extract every medicine in the user's message (a pharmacy bill, "
    "a prescription or a voice note in Hindi, Hinglish or English). Output ONLY one JSON object:\n"
    '{"items": [{"brand": str, "pack_size": int|null, "strips": int|null, "units": int|null, '
    '"amount": float|null, "doses_per_day": int|null}]}\n'
    "brand = brand name and strength in English letters as printed on the strip (e.g. \"Telma 40\"), "
    "without Tab/Tablet/Cap. pack_size = tablets per strip or bottle. strips = number of strips bought. "
    "units = total tablets bought if the bill states it. amount = rupees paid for that medicine. "
    "doses_per_day = how many times a day it is taken. Use null for anything the message does not "
    "state. Never calculate, never guess, never add a medicine that is not in the message.\n\nUSER:\n"
)
FIELDS = ("brand", "pack_size", "strips", "units", "amount", "doses_per_day")

HINGLISH_NUM = {5: "paanch", 10: "das", 20: "bees", 25: "pachchees", 40: "chalis", 50: "pachas",
                80: "assi", 100: "sau", 250: "dhai sau", 500: "paanch sau"}
HINGLISH_DOSE = {1: ["din me ek baar", "roz ek", "subah ek", "raat ko ek", "din me 1 baar"],
                 2: ["din me do baar", "subah shaam", "subah ek raat ek", "do baar roz", "din me 2 baar"],
                 3: ["din me teen baar", "teen baar roz", "subah dopahar raat", "din me 3 baar"]}
HINDI_DOSE = {1: ["दिन में एक बार", "रोज़ सुबह एक", "रात को एक", "दिन में 1 बार"],
              2: ["दिन में दो बार", "सुबह-शाम", "रोज़ दो बार", "दिन में 2 बार"],
              3: ["दिन में तीन बार", "सुबह, दोपहर और रात", "रोज़ तीन बार", "दिन में 3 बार"]}
RX_DOSE = {1: ["OD", "1-0-0", "0-0-1", "once daily", "HS"], 2: ["BD", "1-0-1", "twice daily", "BID"],
           3: ["TDS", "1-1-1", "thrice daily", "TID"]}
SHOPS = ["SHREE MEDICAL STORE", "APOLLO PHARMACY", "JAI AMBE MEDICOS", "NEW LIFE CHEMIST", "MEDPLUS",
         "GUPTA MEDICAL HALL", "SAI KRUPA PHARMA", "JAN SEVA MEDICAL"]
DOCTORS = ["Dr. R. Sharma MBBS", "Dr. A. Khan MD (Med)", "Dr. S. Iyer MBBS DNB", "Dr. P. Verma MD", "Rx"]
LATIN_TAGS = {"sr", "mr", "xl", "er", "cr", "od", "dt", "md", "ls", "duo", "cv", "plus", "forte", "ds", "mcg", "mg", "h", "d3"}


# ---------------------------------------------------------------- text helpers

def phonetic(word: str) -> str:
    """English spelling -> rough ITRANS so brand names read naturally in Devanagari."""
    w = word.lower().replace("ph", "f").replace("x", "ks").replace("q", "k").replace("w", "v")
    w = re.sub(r"c(?=[eiy])", "s", w).replace("ck", "k").replace("c", "k")
    w = re.sub(r"(?<=[^aeiou])y", "i", w)
    w = re.sub(r"([a-z])\1", r"\1", w)          # double letters read as one
    return re.sub(r"a$", "A", w)                 # final -a is long: telma -> तेल्मा


def to_devanagari(name: str) -> str:
    out = []
    for token in name.split():
        if not token.isalpha() or token.lower() in LATIN_TAGS:
            out.append(token)
        else:
            word = sanscript.transliterate(phonetic(token), sanscript.ITRANS, sanscript.DEVANAGARI)
            out.append(word[:-1] if word.endswith("्") else word)   # people do not write a final halant
    return " ".join(out)


def spoken_strength(name: str) -> str:
    m = re.search(r"(\d+)(mg)?$", name, re.IGNORECASE)
    if m and int(m.group(1)) in HINGLISH_NUM:
        return name[: m.start()] + HINGLISH_NUM[int(m.group(1))] + (" mg" if m.group(2) else "")
    return name


def money(value: float, rng: random.Random) -> str:
    return f"{value:.0f}" if value == int(value) and rng.random() < 0.5 else f"{value:.2f}"


# ---------------------------------------------------------------- one item = facts + how it is written

def sample_item(brand: BrandItem | None, rng: random.Random) -> dict:
    if brand is None:
        name = f"{rng.choice(FAKE_BRANDS)} {rng.choice([5, 10, 20, 40, 250, 500])}"
        pack, paid = rng.choice([10, 10, 15, 30]), rng.uniform(1.5, 25)
    else:
        name, pack, paid = short_name(brand.name), brand.pack_count, brand.price_per_unit
        if rng.random() < 0.25:
            paid *= rng.uniform(1.1, 1.8)    # overcharged / old stock: the reader copies, never corrects
    strips = rng.choice([1, 1, 1, 2, 3])
    return {"name": name, "pack": pack, "strips": strips, "amount": round(paid * pack * strips, 2),
            "dose": rng.choice([1, 1, 1, 2, 2, 3])}


def empty_fact(name: str) -> dict:
    return {"brand": name, "pack_size": None, "strips": None, "units": None, "amount": None, "doses_per_day": None}


def bill_row(it: dict, layout: str, rng: random.Random) -> tuple[str, dict]:
    n = it["name"].upper() if rng.random() < 0.6 else it["name"]
    units = it["pack"] * it["strips"]
    fact = {**empty_fact(it["name"]), "amount": it["amount"]}
    if layout == "table":
        batch = f"{rng.choice('ABCDEFGHKLMR')}{rng.randint(1000, 9999)}  {rng.randint(1, 12):02d}/{rng.randint(27, 29)}"
        return f"{n} TAB  {batch}  {units}  {it['amount'] / units:.2f}  {it['amount']:.2f}", {**fact, "units": units}
    if layout == "memo":
        return f"{n} Tab x {units} ........ Rs {money(it['amount'], rng)}", {**fact, "units": units}
    fact = {**fact, "pack_size": it["pack"], "strips": it["strips"]}
    if layout == "strip":
        return f"{n} Tab {it['pack']}'s  {it['strips']} strip  {it['amount']:.2f}", fact
    return f"{n} {it['pack']}x{it['strips']} Rs.{it['amount']:.2f}", fact


def bill(items: list[dict], rng: random.Random) -> tuple[str, list[dict]]:
    layout = rng.choice(["table", "memo", "strip", "plain"])
    head = [f"{rng.choice(SHOPS)}  GSTIN 0{rng.randint(1, 9)}ABCDE{rng.randint(1000, 9999)}F1Z5",
            f"Bill No {rng.randint(100, 9999)}  Date {rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/26"]
    rows = ["Item            Batch   Exp    Qty  Rate   Amt"] if layout == "table" else []
    facts = []
    for it in items:
        row, fact = bill_row(it, layout, rng)
        rows.append(row)
        facts.append(fact)
    total = sum(i["amount"] for i in items)
    tail = rng.choice([f"CGST 2.5% SGST 2.5% incl.  NET {total:.2f}", f"Total {total:.2f}", f"Round off  Total {round(total):.2f}",
                       "Thank you visit again", f"Grand Total Rs {total:.2f}"])
    return "\n".join(head[: rng.randint(0, 2)] + rows + [tail]), facts


def prescription(items: list[dict], rng: random.Random) -> tuple[str, list[dict]]:
    rows = [rng.choice(DOCTORS)]
    for k, it in enumerate(items, 1):
        prefix = rng.choice(["Tab ", "Tab. ", "T. ", ""])
        rows.append(f"{k}) {prefix}{it['name']}  {rng.choice(RX_DOSE[it['dose']])} x {rng.choice([5, 7, 15, 30])} days")
    return "\n".join(rows), [{**empty_fact(it["name"]), "doses_per_day": it["dose"]} for it in items]


def voice_part(it: dict, rng: random.Random, hindi: bool) -> tuple[str, dict]:
    priced, dosed = rng.random() < 0.7, rng.random() < 0.85
    fact = empty_fact(it["name"])
    strip_amount = round(it["amount"] / it["strips"], 2)
    if hindi:
        text = to_devanagari(it["name"]) if rng.random() < 0.6 else it["name"]
        text += " " + rng.choice(HINDI_DOSE[it["dose"]]) if dosed else ""
        text += f", {it['pack']} गोली का पत्ता {money(strip_amount, rng)} रुपये का" if priced else ""
    else:
        text = (spoken_strength(it["name"]) if rng.random() < 0.6 else it["name"]).lower()
        text += " " + rng.choice(HINGLISH_DOSE[it["dose"]]) if dosed else ""
        text += f", {it['pack']} goli ka patta {money(strip_amount, rng)} ka" if priced else ""
    if dosed:
        fact["doses_per_day"] = it["dose"]
    if priced:
        fact.update(pack_size=it["pack"], strips=1, amount=strip_amount)
    return text, fact


def voice(items: list[dict], rng: random.Random, hindi: bool) -> tuple[str, list[dict]]:
    pairs = [voice_part(it, rng, hindi) for it in items]
    opener = rng.choice(["मेरी दवाइयाँ: ", "पापा की दवा: ", "मम्मी रोज़ ये लेती हैं: ", ""]) if hindi else \
        rng.choice(["bhaiya ye dawai check karo: ", "mummy ki dawai: ", "main ye leta hu: ", ""])
    return opener + "; ".join(p[0] for p in pairs), [p[1] for p in pairs]


NEGATIVES = ("bhaiya sugar ki dawai sasti kaha milegi?", "मुझे सिर दर्द है, क्या करूँ?", "Thank you visit again",
             "jan aushadhi kendra kitne baje khulta hai", "Bill No 2231  Date 04/11/26\nTotal 0.00")


# ---------------------------------------------------------------- dataset

def sample_row(pools: dict, rng: random.Random) -> dict:
    if rng.random() < 0.03:
        style, message, facts = "negative", rng.choice(NEGATIVES), []
    else:
        style = rng.choice(["bill", "bill", "prescription", "hinglish", "hindi"])
        items = []
        for _ in range(rng.choice([1, 1, 2, 2, 3, 4])):
            bucket = rng.choices([MATCH, NO_MATCH, GENERIC_NOT_CHEAPER, CANNOT_VERIFY], [0.62, 0.18, 0.08, 0.12])[0]
            brand = rng.choice(pools[bucket]) if bucket != CANNOT_VERIFY and pools.get(bucket) else None
            items.append(sample_item(brand, rng))
        if style == "bill":
            message, facts = bill(items, rng)
        elif style == "prescription":
            message, facts = prescription(items, rng)
        else:
            message, facts = voice(items, rng, hindi=style == "hindi")
    return {"style": style, "message": message, "prompt": EXTRACT_INSTRUCTION + message,
            "completion": json.dumps({"items": facts}, ensure_ascii=False)}


def generate(n: int, split: str, seed: int) -> list[dict]:
    pools = build_pools(load_catalog(), split)
    rng = random.Random(f"extract-{seed}-{split}")
    rows, seen = [], set()
    while len(rows) < n:
        row = sample_row(pools, rng)
        if row["prompt"] in seen:
            continue
        seen.add(row["prompt"])
        rows.append({"id": f"x{split}-{len(rows):05d}", "split": split, **row})
    return rows


def write(rows: list[dict], out: Path, name: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / f"{name}.jsonl").open("w", encoding="utf-8") as handle:
        handle.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    with (out / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("prompt", "completion"))
        writer.writerows((r["prompt"], r["completion"]) for r in rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate DawaSaathi extraction data.")
    parser.add_argument("--train", type=int, default=10000)
    parser.add_argument("--val", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("data/extract"))
    args = parser.parse_args(argv)
    for split, n in (("train", args.train), ("val", args.val)):
        rows = generate(n, split, args.seed)
        write(rows, args.out, split)
        styles: dict[str, int] = defaultdict(int)
        for r in rows:
            styles[r["style"]] += 1
        print(f"{split}: {len(rows)} rows -> {args.out} | styles {dict(styles)}")


if __name__ == "__main__":
    main()
