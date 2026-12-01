"""Load the three sources into comparable Products.

- Jan Aushadhi product list (PMBI, official): generic products with MRP per pack.
- Brand list (community dataset): brand name -> composition, pack, price.
- NPPA ceiling prices (official compendium 2022): price cap per unit for scheduled formulations.

Version 1 covers oral solids (tablets and capsules). Everything else is left unparsed on
purpose and reported as "cannot verify" downstream.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .normalize import (
    Ingredient, Product, canonical_molecule, detect_form, detect_release, make_product, parse_amount,
)

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
PHARMACOPOEIA = r"\b(ip|bp|usp)\b"
FORM_WORDS = r"\b(tablets?|capsules?|film[- ]coated|uncoated|coated|hard|soft|gelatin)\b"


@dataclass(frozen=True)
class GenericItem:
    drug_code: str
    name: str
    product: Product
    pack_count: int
    mrp: float

    @property
    def price_per_unit(self) -> float:
        return round(self.mrp / self.pack_count, 4)


@dataclass(frozen=True)
class BrandItem:
    name: str
    manufacturer: str
    product: Product
    pack_count: int
    price: float

    @property
    def price_per_unit(self) -> float:
        return round(self.price / self.pack_count, 4)


def _ingredient(text: str, amount_text: str | None = None) -> Ingredient | None:
    amount = parse_amount(amount_text if amount_text is not None else text)
    if amount is None:
        return None
    name = re.sub(r"\d+(\.\d+)?\s*(mg|mcg|µg|ug|g|gm|iu)\b", " ", text, flags=re.IGNORECASE)
    molecule, ion = canonical_molecule(name)
    if not molecule or len(molecule) < 3:
        return None
    return Ingredient(molecule, ion, amount[0], amount[1])


def parse_generic_name(name: str) -> Product | None:
    """'Metformin Hydrochloride Prolonged-release 500mg and Glimepiride 2mg Tablets IP' -> Product."""
    form = detect_form(name)
    if not form:
        return None
    release = detect_release(name)
    text = re.sub(PHARMACOPOEIA, " ", name, flags=re.IGNORECASE)
    text = re.sub(FORM_WORDS, " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(sustained|extended|prolonged|controlled|modified|delayed)[- ]release\b|\b(sr|er|xr|pr|cr|mr|dt|ec|gastro[- ]resistant|dispersible|enteric|chewable)\b",
                  " ", text, flags=re.IGNORECASE)
    parts = [p.strip() for p in re.split(r"\band\b|,|\+", text, flags=re.IGNORECASE) if p.strip()]
    ingredients = [_ingredient(p) for p in parts]
    if not ingredients or any(i is None for i in ingredients):
        return None
    return make_product(ingredients, form, release)


def _pack_count(label: str) -> int | None:
    match = re.match(r"\s*(\d+)\s*'?s\b", label) or re.search(r"(?:strip|bottle|box|pack) of (\d+) (?:tablet|capsule)", label, re.IGNORECASE)
    return int(match.group(1)) if match else None


def load_generics(path: Path = RAW / "janaushadhi_products.csv") -> tuple[list[GenericItem], dict]:
    items, total, skipped_price = [], 0, 0
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            total += 1
            product = parse_generic_name(row["Generic Name"])
            count = _pack_count(row["Unit Size"])
            try:
                mrp = float(row["MRP"])
            except ValueError:
                mrp = 0.0
            if product is None or count is None:
                continue
            if mrp <= 0:
                skipped_price += 1
                continue
            items.append(GenericItem(row["Drug Code"], row["Generic Name"], product, count, mrp))
    return items, {"rows": total, "parsed_with_price": len(items), "parsed_but_no_price": skipped_price}


def parse_brand(row: dict) -> Product | None:
    """Brand row with short_composition1/2 like 'Telmisartan (40mg)'."""
    label = f"{row['name']} {row['pack_size_label']}"
    form = detect_form(label)
    if not form:
        return None
    ingredients = []
    for field in ("short_composition1", "short_composition2"):
        text = (row.get(field) or "").strip()
        if not text:
            continue
        match = re.match(r"(.*?)\((.*?)\)", text)
        if not match:
            return None
        ingredient = _ingredient(match.group(1), match.group(2))
        if ingredient is None:          # e.g. "(NA)" strength: cannot verify
            return None
        ingredients.append(ingredient)
    if not ingredients:
        return None
    return make_product(ingredients, form, detect_release(label))


def load_brands(path: Path = RAW / "brands.csv") -> tuple[list[BrandItem], dict]:
    items, total = [], 0
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            total += 1
            if row.get("Is_discontinued") == "TRUE":
                continue
            product = parse_brand(row)
            count = _pack_count(row["pack_size_label"])
            try:
                price = float(row["price(₹)"])
            except ValueError:
                continue
            if product is None or count is None or price <= 0:
                continue
            items.append(BrandItem(row["name"].strip(), row["manufacturer_name"], product, count, price))
    return items, {"rows": total, "parsed": len(items)}


# ---------------------------------------------------------------- NPPA ceiling prices

NPPA_LINE = re.compile(
    r"^(?:(?P<code>\d+(?:\.\d+)+)\s+(?P<medicine>[A-Za-z][A-Za-z0-9 ,()\-+/]*?)\s+)?"
    r"(?P<form>Tablet|Capsule)\s+(?P<detail>.*?)\s+1\s+(?:Tablet|Capsule)\s+(?P<price>\d+(?:\.\d+)?)\s+"
    r"(?P<so>\d{3,4}\(E\))\s+(?P<date>\d{2}\.\d{2}\.\d{4})\s*$"
)


@dataclass(frozen=True)
class CeilingPrice:
    medicine: str
    product: Product
    ceiling_per_unit: float      # Rs, excluding GST, as notified
    notification: str            # e.g. "1499(E) 30.03.2022"


def load_ceiling_prices(path: Path = RAW / "nppa_compendium_2022.txt") -> tuple[list[CeilingPrice], dict]:
    """Single-ingredient oral solids with a per-tablet/capsule ceiling. Wrapped lines are skipped."""
    prices, current, matched = [], None, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        match = NPPA_LINE.match(line.strip())
        if not match:
            head = re.match(r"^\d+(?:\.\d+)+\s+([A-Za-z][A-Za-z ,()\-]+?)\s+(?:Tablet|Capsule|Injection|Oral|Powder|Cream)", line.strip())
            if head:
                current = head.group(1)
            continue
        medicine = match.group("medicine") or current
        if match.group("medicine"):
            current = medicine
        if not medicine:
            continue
        detail = match.group("detail")
        ingredient = _ingredient(medicine, detail)
        if ingredient is None:
            continue
        form = "tablet" if match.group("form") == "Tablet" else "capsule"
        product = make_product([ingredient], form, detect_release(detail))
        prices.append(CeilingPrice(medicine.strip(), product, float(match.group("price")),
                                   f"{match.group('so')} {match.group('date')}"))
        matched += 1
    return prices, {"parsed": matched}
