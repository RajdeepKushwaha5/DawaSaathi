"""Build DawaSaathi training/validation data. Every number in every answer comes from engine.check().

Usage:  python -m dawasaathi.dataset --train 3000 --val 300 --seed 7 --out data
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import random
import zlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .catalog import BrandItem, GenericItem
from .engine import CANNOT_VERIFY, GENERIC_NOT_CHEAPER, MATCH, NO_MATCH, Catalog, Verdict, check, load_catalog
from .pricing import max_legal_price_per_unit

LOG = logging.getLogger("dawasaathi")

INSTRUCTION = (
    "You are DawaSaathi. Check every medicine in the user's message using ONLY the CONTEXT below. "
    "For each one: say whether Jan Aushadhi has the exact same medicine (same salt, strength, form and "
    "release), compare prices per tablet/capsule, compute the monthly saving for the stated dose, and flag "
    "any price above the legal NPPA maximum. Never suggest a medicine that is not an exact match. "
    "Answer in simple Hindi in the standard DawaSaathi format.\n\n"
)
DOSE_HI = {1: "रोज़ एक बार", 2: "रोज़ दो बार", 3: "रोज़ तीन बार", 4: "रोज़ चार बार"}
UNIT_HI = {"tablet": "गोली", "capsule": "कैप्सूल"}
FORM_HI = {"tablet": "गोली", "capsule": "कैप्सूल"}
RELEASE_HI = {"IR": "", "MR": "धीरे घुलने वाली", "EC": "गैस्ट्रो-रेज़िस्टेंट", "DT": "घुलनशील", "ODT": "मुँह में घुलने वाली", "CHEW": "चबाने वाली"}
SAFETY = "ध्यान दें: दवा बदलने से पहले अपने डॉक्टर या फ़ार्मासिस्ट से ज़रूर पूछें। यह जानकारी है, चिकित्सा सलाह नहीं।"
COMPLAINT = "शिकायत: फ़ार्मा जन समाधान (NPPA) टोल-फ़्री 1800-111-255"
FAKE_BRANDS = ("Zylotab", "Curivex", "Nerapil", "Dolvex", "Mediquin", "Glucorin", "Hepazon", "Ventrix")


@dataclass(frozen=True)
class Line:
    brand: BrandItem | None
    display_name: str
    units_per_day: int
    paid_per_unit: float
    price_source: str          # "paid" (from bill/user) or "listed" (catalogue MRP)
    strips: int
    verdict: Verdict
    dose_stated: bool = True   # False for pharmacy bills, which carry no dose


def composition_text(item: BrandItem) -> str:
    parts = [f"{i.molecule.title()} {i.amount:g}{'mg' if i.unit == 'mg' else ' IU'}" for i in item.product.ingredients]
    release = item.product.release
    return " + ".join(parts) + (f" ({release})" if release != "IR" else "")


def distractors(item: BrandItem, by_molecule: dict, rng: random.Random, k: int = 2) -> list[GenericItem]:
    molecules = sorted({i.molecule for i in item.product.ingredients})   # sorted: sets have no stable order
    pool = [g for m in molecules for g in by_molecule.get(m, []) if g.product.key != item.product.key]
    rng.shuffle(pool)
    seen, out = set(), []
    for g in pool:
        if g.drug_code not in seen:
            seen.add(g.drug_code)
            out.append(g)
        if len(out) == k:
            break
    return out


def context_block(lines: list[Line], catalog: Catalog, by_molecule: dict, rng: random.Random) -> str:
    rows = ["CONTEXT:"]
    for n, line in enumerate(lines, 1):
        if line.brand is None:
            rows.append(f"[{n}] {line.display_name}: NOT FOUND in brand database")
            continue
        b = line.brand
        rows.append(f"[{n}] {b.name}: {composition_text(b)}, {b.product.form}; listed MRP Rs {b.price:.2f} per {b.pack_count}")
        candidates = list(catalog.generics_by_key.get(b.product.key, [])[:1]) + distractors(b, by_molecule, rng)
        rng.shuffle(candidates)
        for g in candidates:
            rows.append(f"    Jan Aushadhi #{g.drug_code}: {g.name}; MRP Rs {g.mrp:.2f} per {g.pack_count}")
        ceiling = catalog.ceilings_by_key.get(b.product.key)
        if ceiling:
            rows.append(f"    NPPA ceiling: Rs {ceiling.ceiling_per_unit:.2f} per {b.product.form} ({ceiling.notification}); "
                        f"legal max incl. revisions + GST: Rs {max_legal_price_per_unit(ceiling.ceiling_per_unit):.2f}")
    return "\n".join(rows)


def dose_text(line: Line) -> str:
    if line.units_per_day == 1 and line.dose_stated is False:
        return "रोज़ एक गोली मानकर (बिल में खुराक नहीं लिखी)"
    return DOSE_HI[line.units_per_day]


def answer(lines: list[Line]) -> str:
    out, total = ["दवा जाँच — DawaSaathi"], 0.0
    for n, line in enumerate(lines, 1):
        v = line.verdict
        if line.brand is None:
            out += [f"{n}. {line.display_name}", "   ❓ यह दवा हमारे डेटा में नहीं मिली, इसलिए जाँच नहीं हो सकी। फ़ार्मासिस्ट से साल्ट का नाम पूछें।"]
            continue
        b, unit = line.brand, UNIT_HI[line.brand.product.form]
        kind = " ".join(x for x in (RELEASE_HI[b.product.release], FORM_HI[b.product.form]) if x)
        out.append(f"{n}. {b.name} — {composition_text(b)} ({kind})")
        price_label = "आपकी कीमत" if line.price_source == "paid" else "बाज़ार कीमत"
        if v.status == MATCH:
            g = v.generic
            out += [f"   ✅ जन औषधि में बिल्कुल यही दवा मिलती है: {g.name} (कोड {g.drug_code})",
                    f"   {price_label}: ₹{line.paid_per_unit:.2f}/{unit} | जन औषधि: ₹{g.price_per_unit:.2f}/{unit}",
                    f"   {dose_text(line)} के हिसाब से महीने की बचत: ₹{v.savings['monthly_saving']:.2f} ({v.savings['percent']:g}%)"]
            total += v.savings["monthly_saving"]
        elif v.status == GENERIC_NOT_CHEAPER:
            g = v.generic
            out.append(f"   ℹ️ जन औषधि में यही दवा है ({g.name}), पर वह सस्ती नहीं है: ₹{g.price_per_unit:.2f} बनाम ₹{line.paid_per_unit:.2f}/{unit}।")
        else:
            out.append("   ❌ जन औषधि में बिल्कुल यही दवा (यही साल्ट, ताक़त और रूप) नहीं मिली। मिलती-जुलती दवा न लें — फ़ार्मासिस्ट से पूछें।")
        if v.overcharged and line.price_source == "paid":
            out += [f"   ⚠️ ज़्यादा कीमत: इसकी अधिकतम कानूनी कीमत ₹{v.max_legal_per_unit:.2f}/{unit} है (NPPA सीमा + GST), "
                    f"पर आपसे ₹{line.paid_per_unit:.2f}/{unit} लिए गए।", f"   {COMPLAINT}"]
    if total > 0:
        out.append(f"कुल मासिक बचत: ₹{total:.2f} | सालाना: ₹{total * 12:.2f}")
    out.append(SAFETY)
    return "\n".join(out)


# ---------------------------------------------------------------- user messages in four styles

def short_name(name: str) -> str:
    return name.replace(" Tablet", "").replace(" Capsule", "")


def user_message(lines: list[Line], style: str, rng: random.Random) -> str:
    def amount(line: Line) -> float:
        return round(line.paid_per_unit * line.brand.pack_count * line.strips, 2)

    pattern = {1: "1-0-0", 2: "1-0-1", 3: "1-1-1"}
    if style == "bill":
        rows = ["Pharmacy bill:"]
        for line in lines:
            if line.brand is None:
                rows.append(f"{line.display_name} 1x10 Rs.{rng.randint(80, 400)}.00")
            else:
                rows.append(f"{short_name(line.brand.name)} {line.brand.pack_count}x{line.strips} Rs.{amount(line):.2f}")
        return "\n".join(rows)
    if style == "prescription":
        return "Prescription:\n" + "\n".join(
            f"Tab {short_name(l.brand.name) if l.brand else l.display_name} {pattern[l.units_per_day]} x 30 days" for l in lines)
    parts = []
    for line in lines:
        name = short_name(line.brand.name) if line.brand else line.display_name
        if style == "hinglish":
            price = f", {line.brand.pack_count} goli ka patta Rs {line.paid_per_unit * line.brand.pack_count:.0f} ka" if line.brand and line.price_source == "paid" else ""
            parts.append(f"{name} din me {line.units_per_day} baar{price}")
        else:
            price = f", {line.brand.pack_count} गोली का पत्ता ₹{line.paid_per_unit * line.brand.pack_count:.0f} का" if line.brand and line.price_source == "paid" else ""
            parts.append(f"{name} दिन में {line.units_per_day} बार{price}")
    opener = "Main ye dawai leta hu: " if style == "hinglish" else "मैं ये दवाइयाँ लेता हूँ: "
    return opener + "; ".join(parts)


# ---------------------------------------------------------------- sampling

def make_line(brand: BrandItem | None, catalog: Catalog, style: str, rng: random.Random) -> Line:
    # Bills do not state the dose: assume one a day and say so (never invent a dose).
    units = 1 if style == "bill" else rng.choice([1, 1, 1, 2, 2, 3])
    if brand is None:
        name = f"{rng.choice(FAKE_BRANDS)} {rng.choice([5, 10, 20, 40, 250, 500])}"
        return Line(None, name, units, 0.0, "paid", 1, Verdict(CANNOT_VERIFY, name))
    source = "listed" if style == "prescription" else "paid"
    paid = brand.price_per_unit
    ceiling = catalog.ceilings_by_key.get(brand.product.key)
    if source == "paid" and ceiling and rng.random() < 0.35:
        paid = max_legal_price_per_unit(ceiling.ceiling_per_unit) * rng.uniform(1.15, 1.8)
    if style in ("hinglish", "hindi") and source == "paid":
        strip_said = float(f"{round(paid, 2) * brand.pack_count:.0f}")   # exactly the strip price the message states
        paid = strip_said / brand.pack_count
    paid = round(paid, 2)
    verdict = check(brand.product, brand.name, paid, units, catalog)
    return Line(brand, brand.name, units, paid, source, rng.choice([1, 1, 2]), verdict, dose_stated=style != "bill")


def build_pools(catalog: Catalog, split: str, val_share: float = 0.15) -> dict[str, list[BrandItem]]:
    """Brand-level split: validation brands never appear in training."""
    pools: dict[str, list[BrandItem]] = defaultdict(list)
    for brand in catalog.brands_by_name.values():
        in_val = zlib.crc32(brand.name.lower().encode()) % 1000 < val_share * 1000
        if in_val != (split == "val"):
            continue
        verdict = check(brand.product, brand.name, brand.price_per_unit, 1, catalog)
        pools[verdict.status].append(brand)
    return pools


def sample_example(pools: dict, catalog: Catalog, by_molecule: dict, rng: random.Random) -> dict:
    style = rng.choice(["bill", "bill", "prescription", "hinglish", "hindi"])
    lines = []
    for _ in range(rng.choice([1, 1, 2, 2, 3, 4])):
        bucket = rng.choices([MATCH, NO_MATCH, GENERIC_NOT_CHEAPER, CANNOT_VERIFY], [0.62, 0.18, 0.08, 0.12])[0]
        brand = rng.choice(pools[bucket]) if bucket != CANNOT_VERIFY and pools.get(bucket) else None
        if style == "prescription" and brand is None:
            brand = rng.choice(pools[MATCH])
        lines.append(make_line(brand, catalog, style, rng))
    message = user_message(lines, style, rng)
    prompt = INSTRUCTION + context_block(lines, catalog, by_molecule, rng) + "\n\nUSER:\n" + message
    return {
        "style": style, "prompt": prompt, "completion": answer(lines),
        "expected": [{"brand": l.display_name, "status": l.verdict.status,
                      "generic_code": l.verdict.generic.drug_code if l.verdict.generic else None,
                      "monthly_saving": l.verdict.savings.get("monthly_saving") if l.verdict.status == MATCH else None,
                      "overcharged": bool(l.verdict.overcharged and l.price_source == "paid")} for l in lines],
    }


def generate(n: int, split: str, seed: int) -> list[dict]:
    catalog = load_catalog()
    by_molecule: dict[str, list[GenericItem]] = defaultdict(list)
    for items in catalog.generics_by_key.values():
        for g in items:
            for i in g.product.ingredients:
                by_molecule[i.molecule].append(g)
    pools = build_pools(catalog, split)
    rng = random.Random(f"{seed}-{split}")
    rows, seen = [], set()
    while len(rows) < n:
        example = sample_example(pools, catalog, by_molecule, rng)
        if example["prompt"] in seen:
            continue
        seen.add(example["prompt"])
        rows.append({"id": f"{split}-{len(rows):05d}", "split": split, **example})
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
    parser = argparse.ArgumentParser(description="Generate DawaSaathi data.")
    parser.add_argument("--train", type=int, default=3000)
    parser.add_argument("--val", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for split, n in (("train", args.train), ("val", args.val)):
        rows = generate(n, split, args.seed)
        write(rows, args.out, split)
        statuses: dict[str, int] = defaultdict(int)
        for r in rows:
            for e in r["expected"]:
                statuses[e["status"]] += 1
        LOG.info("%s: %d rows -> %s | line statuses %s", split, len(rows), args.out, dict(statuses))


if __name__ == "__main__":
    main()
