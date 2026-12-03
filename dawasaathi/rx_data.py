"""Run-4 prescriptions: closer to what Indian doctors actually write.

Run 2/3 prescriptions were tidy one-liners ("1) Tab Telma 40  BD x 7 days"). Real prescriptions
(see the 16-image real-world test) also carry clinic headers with phone and registration numbers,
complaints and vitals (BP 140/90, PR 80 bpm), dates, SOS medicines, capsule and syrup prefixes,
"after food" notes, dose codes written with long dashes (1 — 0 — 1) and the dose on its own line.
Only general patterns are used: no medicine from the real-world test is copied.

Labels follow the same contract: only the facts written (brand, doses_per_day); an SOS medicine has
no fixed daily dose (null); vitals, dates and phone numbers are never facts.
"""

from __future__ import annotations

import json
import random

from .dataset import build_pools, short_name
from .engine import CANNOT_VERIFY, GENERIC_NOT_CHEAPER, MATCH, NO_MATCH, load_catalog
from .extract_data import EXTRACT_INSTRUCTION, empty_fact, sample_item

CLINICS = ["SAI CLINIC\nDr. Y. Lavanya MBBS  Regd No. : {reg}\nPh: {phone}",
           "Dr. R. K. Mehta M.B.B.S., M.D. (Medicine)\nReg. No. {reg}  Mob: {phone}",
           "CITY CARE HOSPITAL\nOPD PRESCRIPTION  Ph: {phone}",
           "Dr. S. Banerjee MD (Ped)  Reg. No. {reg}\nTimings: 10.00 AM to 1.00 PM, 6.00 PM to 8.30 PM",
           "Shree Clinic, {area}\nDr. A. Kulkarni MBBS, DNB  Reg {reg}",
           "Rx"]
AREAS = ["Miyapur, Hyderabad", "Bandra, Mumbai", "Rajinder Nagar, New Delhi", "Salt Lake, Kolkata", "Gomti Nagar, Lucknow"]
COMPLAINTS = ["c/o fever x 3 days", "C/O cough & cold x 2 days", "K/C/O HTN, DM", "pain abdomen x 2 days",
              "Gastritis x 1 week", "c/o body ache", "Allergic rhinitis", "c/o burning micturition", "Headache x 3 days"]
CODES = {1: ["1-0-0", "0-0-1", "0-1-0"], 2: ["1-0-1"], 3: ["1-1-1"]}
WORDS = {1: ["OD", "once a day", "HS", "1 tab OD", "once daily"], 2: ["BD", "twice a day", "1 tab BD", "twice daily"],
         3: ["TDS", "thrice daily", "TID", "1 tab TDS"]}
DASHES = ["-", " - ", "—", " — ", "–", "---"]
SOS = ["SOS", "SOS for fever", "SOS for pain", "if needed", "SOS for fever/pain"]
TIMING = ["after food", "before food", "after meals", "(empty stomach)", "", "", ""]
DURATION = ["x 5 days", "x 7 days", "x 1 week", "for 30 days", "x 3d", "-- 15 days", "x 10 days", ""]
BULLETS = ["- ", "• ", "{k}) ", "{k}. ", "", "→ "]


def vitals(rng: random.Random) -> str:
    return rng.choice([f"BP - {rng.randint(100, 160)}/{rng.randint(60, 100)} mmHg", f"PR - {rng.randint(60, 110)} bpm",
                       f"Wt {rng.randint(8, 90)} kg", f"Temp {rng.choice([98, 99, 100, 101])}F", f"SpO2 {rng.randint(92, 99)}%"])


def dose_text(dose: int, rng: random.Random) -> str:
    if rng.random() < 0.55:
        return rng.choice(DASHES).join(rng.choice(CODES[dose]).split("-"))
    return rng.choice(WORDS[dose])


def prefix(form: str, rng: random.Random) -> str:
    if form == "capsule":
        return rng.choice(["Cap ", "Cap. ", "C. ", "CAP "])
    if form == "tablet":
        return rng.choice(["Tab ", "Tab. ", "T. ", "TAB ", "Tab- "])
    return ""


def item_lines(k: int, it: dict, rng: random.Random) -> tuple[list[str], dict]:
    sos = rng.random() < 0.12
    head = rng.choice(BULLETS).format(k=k) + prefix(it["form"], rng) + it["name"]
    dose = rng.choice(SOS) if sos else dose_text(it["dose"], rng)
    tail = " ".join(x for x in (dose, rng.choice(DURATION), rng.choice(TIMING)) if x)
    lines = [head, "     " + tail] if rng.random() < 0.5 else [f"{head}  {tail}"]
    return lines, {**empty_fact(it["name"]), "doses_per_day": None if sos else it["dose"]}


def prescription_v2(items: list[dict], rng: random.Random) -> tuple[str, list[dict]]:
    header = rng.choice(CLINICS).format(reg=rng.randint(10000, 99999), phone=f"9{rng.randint(100000000, 999999999)}",
                                        area=rng.choice(AREAS))
    lines = [header, f"Date: {rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/{rng.choice([2024, 2025, 2026])}"]
    lines += rng.sample(COMPLAINTS, rng.choice([0, 1, 2])) + [vitals(rng) for _ in range(rng.choice([0, 1, 2]))]
    lines.append(rng.choice(["Rx", "Rx,", "R/", "Adv:"]))
    facts = []
    for k, it in enumerate(items, 1):
        more, fact = item_lines(k, it, rng)
        lines += more
        facts.append(fact)
    if rng.random() < 0.4:
        lines.append(rng.choice(["Review after 1 week", "f/u after 5 days with reports", "Plenty of oral fluids"]))
    return "\n".join(lines), facts


def generate(n: int, seed: str = "rx2", split: str = "train") -> list[dict]:
    """split "train" for training rows; "val" draws only validation-split brands (never seen in training)."""
    pools = build_pools(load_catalog(), split)
    rng = random.Random(seed)
    rows = []
    while len(rows) < n:
        items = []
        for _ in range(rng.choice([1, 2, 2, 3, 3, 4, 5])):
            bucket = rng.choices([MATCH, NO_MATCH, GENERIC_NOT_CHEAPER, CANNOT_VERIFY], [0.62, 0.18, 0.08, 0.12])[0]
            brand = rng.choice(pools[bucket]) if bucket != CANNOT_VERIFY and pools.get(bucket) else None
            item = sample_item(brand, rng)
            items.append({**item, "form": brand.product.form if brand else rng.choice(["tablet", "capsule"])})
        message, facts = prescription_v2(items, rng)
        rows.append({"id": f"{'xrx2' if split == 'train' else 'vrx2'}-{len(rows):05d}", "split": split, "style": "prescription",
                     "message": message, "prompt": EXTRACT_INSTRUCTION + message,
                     "completion": json.dumps({"items": facts}, ensure_ascii=False)})
    return rows


__all__ = ["generate", "prescription_v2", "short_name"]
