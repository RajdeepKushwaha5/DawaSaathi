"""Neurosymbolic DawaSaathi: the model reads, code decides.

    message -> extractor (LLM, JSON only) -> validate -> resolve brand -> per-unit price
            -> engine.check() -> fixed Hindi template (dataset.answer)

Each fact carries a confidence: 1.0 (stated and consistent), 0.5 (needs the user's confirmation),
0.0 (unusable). Anything below 1.0 is surfaced as a confirmation question instead of being
answered as if it were certain; that is what keeps "confidently wrong" at zero.
"""

from __future__ import annotations

import difflib
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache

from .catalog import BrandItem
from .dataset import DOSE_HI, Line, answer
from .engine import CANNOT_VERIFY, Catalog, Verdict, check, load_catalog
from .extract_data import FIELDS
from .pricing import max_legal_price_per_unit

SURE, CONFIRM, UNUSABLE = 1.0, 0.5, 0.0
FUZZY_CUTOFF = 0.88
PRICE_SANITY = (0.2, 5.0)      # paid / listed per unit outside this band = probable misread
OVERCHARGE_ROOM = 3.0          # ...unless still within 3x the legal NPPA maximum (a real overcharge, not a misread)
MAX_ITEMS = 12


class ExtractionError(ValueError):
    """The extractor's output is not the JSON contract."""


@dataclass(frozen=True)
class Fact:
    brand_text: str
    brand: BrandItem | None
    brand_confidence: float
    paid_per_unit: float | None
    price_source: str
    price_confidence: float
    doses_per_day: int
    dose_stated: bool
    strips: int


@dataclass(frozen=True)
class Result:
    text: str
    facts: tuple[Fact, ...]
    confirmations: tuple[str, ...] = field(default_factory=tuple)

    @property
    def certain(self) -> bool:
        return not self.confirmations


# ---------------------------------------------------------------- 1. validate the extractor's JSON

def parse_extraction(raw: str) -> list[dict]:
    """Strict schema check. Raises ExtractionError so the caller can retry once, then abstain."""
    match = re.search(r"\{.*\}", raw or "", re.DOTALL)
    if not match:
        raise ExtractionError("no JSON object")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as error:
        raise ExtractionError(f"bad JSON: {error.msg}") from error
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        raise ExtractionError("items must be a list")
    clean = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("brand"), str) or not item["brand"].strip():
            raise ExtractionError("every item needs a brand string")
        clean.append({k: _number(item.get(k), k) if k != "brand" else item["brand"].strip() for k in FIELDS})
    return clean


def _number(value, key: str):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ExtractionError(f"{key} must be a positive number or null")
    return float(value) if key == "amount" else int(value)


# ---------------------------------------------------------------- 2. resolve the brand against the catalogue

def norm(name: str) -> str:
    name = re.sub(r"\b(tab(let)?s?|cap(sule)?s?)\b\.?", " ", name.lower())
    return re.sub(r"[^a-z0-9]", "", name)


@lru_cache(maxsize=1)
def brand_index() -> tuple[dict[str, list[BrandItem]], dict[str, list[str]]]:
    by_norm: dict[str, list[BrandItem]] = defaultdict(list)
    for brand in load_catalog().brands_by_name.values():
        by_norm[norm(brand.name)].append(brand)
    by_prefix: dict[str, list[str]] = defaultdict(list)
    for key in by_norm:
        by_prefix[key[:2]].append(key)
    return dict(by_norm), dict(by_prefix)


def resolve_brand(text: str) -> tuple[BrandItem | None, float]:
    by_norm, by_prefix = brand_index()
    key = norm(text)
    if not key:
        return None, UNUSABLE
    hits = by_norm.get(key) or by_norm.get(key.replace("mg", ""))
    if hits:
        return hits[0], SURE if len({h.product.key for h in hits}) == 1 else CONFIRM
    close = difflib.get_close_matches(key, by_prefix.get(key[:2], []), n=1, cutoff=FUZZY_CUTOFF)
    if close:
        return by_norm[close[0]][0], CONFIRM
    return None, SURE      # confidently unknown: the answer says "not in our data"


# ---------------------------------------------------------------- 3. price per unit, dose

def unit_price(item: dict, brand: BrandItem | None) -> tuple[float | None, str, float, int]:
    """(price per tablet, source, confidence, strips). Computed here, never by the model."""
    amount, units, pack, strips = item["amount"], item["units"], item["pack_size"], item["strips"]
    if amount is None:
        return (round(brand.price_per_unit, 2) if brand else None), "listed", SURE, strips or 1
    if units is None and pack is not None:
        units = pack * (strips or 1)
    confidence = SURE
    if units is None:                        # amount without a quantity: assume one strip, ask the user
        if brand is None:
            return None, "paid", CONFIRM, 1
        units, confidence = brand.pack_count * (strips or 1), CONFIRM
    paid = round(amount / units, 2)
    if brand is not None and not plausible_price(paid, brand):
        confidence = CONFIRM                 # probable misread (e.g. strip price read as tablet price)
    return paid, "paid", confidence, strips or max(1, units // (pack or units))


def plausible_price(paid: float, brand: BrandItem) -> bool:
    ratio = paid / brand.price_per_unit
    if PRICE_SANITY[0] <= ratio <= PRICE_SANITY[1]:
        return True
    ceiling = load_catalog().ceilings_by_key.get(brand.product.key)
    return ratio > 1 and ceiling is not None and paid <= OVERCHARGE_ROOM * max_legal_price_per_unit(ceiling.ceiling_per_unit)


def to_fact(item: dict) -> Fact:
    brand, brand_conf = resolve_brand(item["brand"])
    paid, source, price_conf, strips = unit_price(item, brand)
    doses = item["doses_per_day"]
    stated = doses is not None and doses in DOSE_HI
    return Fact(item["brand"], brand, brand_conf, paid, source, price_conf, doses if stated else 1, stated, strips)


# ---------------------------------------------------------------- 4. decide and render

def to_line(fact: Fact, catalog: Catalog) -> Line:
    if fact.brand is None:
        return Line(None, fact.brand_text, fact.doses_per_day, 0.0, "paid", 1, Verdict(CANNOT_VERIFY, fact.brand_text))
    paid = fact.paid_per_unit if fact.paid_per_unit is not None else round(fact.brand.price_per_unit, 2)
    verdict = check(fact.brand.product, fact.brand.name, paid, fact.doses_per_day, catalog)
    return Line(fact.brand, fact.brand.name, fact.doses_per_day, paid, fact.price_source, fact.strips, verdict,
                dose_stated=fact.dose_stated)


def confirmation(fact: Fact) -> str | None:
    if fact.brand_confidence < SURE and fact.brand is not None:
        return f"क्या आपकी दवा \"{fact.brand.name}\" है? (बिल पर लिखा: {fact.brand_text})"
    if fact.price_confidence < SURE:
        return f"{fact.brand.name if fact.brand else fact.brand_text}: कितनी गोलियाँ ली और कुल कितने रुपये दिए?"
    return None


def run(items: list[dict], catalog: Catalog | None = None) -> Result:
    catalog = catalog or load_catalog()
    facts = tuple(to_fact(item) for item in items)
    if not facts:
        return Result("कोई दवा नहीं मिली। बिल या पर्चे की साफ़ फ़ोटो भेजें, या दवा का नाम लिखें।", facts,
                      ("कोई दवा नहीं मिली",))
    asks = tuple(q for q in map(confirmation, facts) if q)
    return Result(answer([to_line(f, catalog) for f in facts]), facts, asks)


def run_raw(raw: str, catalog: Catalog | None = None) -> Result:
    """Model output -> Result. Unparseable output abstains instead of guessing."""
    try:
        return run(parse_extraction(raw), catalog)
    except ExtractionError as error:
        return Result("माफ़ कीजिए, बिल ठीक से पढ़ा नहीं जा सका। कृपया साफ़ फ़ोटो दोबारा भेजें।", (), (f"unreadable: {error}",))
