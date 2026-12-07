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

from .ask_i18n import ask
from .catalog import BrandItem
from .dataset import DOSE_HI, Line, answer
from .engine import CANNOT_VERIFY, Catalog, Verdict, check, load_catalog
from .extract_data import FIELDS, HINGLISH_NUM
from .pricing import max_legal_price_per_unit

SURE, CONFIRM, UNUSABLE = 1.0, 0.5, 0.0
FUZZY_CUTOFF = 0.88
PRICE_SANITY = (0.2, 5.0)      # paid / listed per unit outside this band = probable misread
OVERCHARGE_ROOM = 3.0          # ...unless still within 3x the legal NPPA maximum (a real overcharge, not a misread)
MAX_ITEMS = 12
OCR_FOLD = str.maketrans({"0": "o", "1": "l", "i": "l", "5": "s", "8": "b", "|": "l"})   # look-alikes OCR swaps
DOSE_CODE = re.compile(r"([0-4])\s*[-–—]+\s*([0-4])\s*[-–—]+\s*([0-4])(?!\d)")          # 1-0-1 / 1—0—1 = morning-noon-night
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
DIGITS = re.compile(r"[\d.]+")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
SPOKEN = {word: str(n) for n, word in HINGLISH_NUM.items() if " " not in word}       # "chalis" -> "40"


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


def fold(text: str) -> str:
    """norm() with OCR look-alikes merged, so "Apln 5mg" and "Apin 5mg" compare equal."""
    return norm(text).replace("rn", "m").translate(OCR_FOLD)


@dataclass(frozen=True)
class BrandIndex:
    by_norm: dict[str, list[BrandItem]]
    by_fold: dict[str, list[BrandItem]]
    by_prefix: dict[str, list[str]]
    by_initial: dict[str, list[str]]


@lru_cache(maxsize=1)
def brand_index() -> BrandIndex:
    by_norm: dict[str, list[BrandItem]] = defaultdict(list)
    by_fold: dict[str, list[BrandItem]] = defaultdict(list)
    for brand in load_catalog().brands_by_name.values():
        by_norm[norm(brand.name)].append(brand)
        by_fold[fold(brand.name)].append(brand)
    by_prefix: dict[str, list[str]] = defaultdict(list)
    by_initial: dict[str, list[str]] = defaultdict(list)
    for key in by_norm:
        by_prefix[key[:2]].append(key)
        by_initial[key[:1]].append(key)
    return BrandIndex(dict(by_norm), dict(by_fold), dict(by_prefix), dict(by_initial))


def one_product(hits: list[BrandItem]) -> float:
    return SURE if len({h.product.key for h in hits}) == 1 else CONFIRM


def resolve_brand(text: str) -> tuple[BrandItem | None, float]:
    index = brand_index()
    key = norm(text)
    if not key:
        return None, UNUSABLE
    hits = index.by_norm.get(key) or index.by_norm.get(key.replace("mg", ""))
    if hits:
        return hits[0], one_product(hits)
    folded = index.by_fold.get(fold(text))
    if folded:                                   # same letters up to OCR look-alikes (l/1/i, O/0, rn/m)
        return folded[0], one_product(folded)
    for bucket in (index.by_prefix.get(key[:2], []), index.by_initial.get(key[:1], [])):
        close = difflib.get_close_matches(key, bucket, n=1, cutoff=FUZZY_CUTOFF)
        if close:
            return index.by_norm[close[0]][0], CONFIRM
    return None, SURE      # confidently unknown: the answer says "not in our data"


# ---------------------------------------------------------------- 2b. check the reading against the source text

def numbers(text: str) -> set[str]:
    return set(NUMBER.findall(text))


def grounded(brand_text: str, source: str | None) -> bool:
    """The brand the model returned must be in the message (up to OCR look-alikes): its letters, and
    its strength either as digits or spoken ("telma chalis" = Telma 40). Devanagari names are
    transliterated by design, so they are not letter-checked."""
    if source is None or DEVANAGARI.search(source) or fold(brand_text) in fold(source):
        return True
    letters = fold(DIGITS.sub("", brand_text))
    spoken = " ".join(SPOKEN.get(word, word) for word in re.findall(r"[a-z0-9.]+", source.lower()))
    return bool(letters) and letters in fold(DIGITS.sub("", source)) and numbers(brand_text) <= numbers(spoken)


def dose_code(brand_text: str, source: str | None) -> int | None:
    """Doses per day from a 1-0-1 style code on the brand's own line; code reads it, not the model."""
    if not source:
        return None
    key = fold(brand_text)
    lines = source.splitlines()
    for k, line in enumerate(lines):
        if not key or key not in fold(line):
            continue
        codes = DOSE_CODE.findall(line)
        if not codes and k + 1 < len(lines):                 # dose written on its own line under the name
            below = DOSE_CODE.search(lines[k + 1])
            if below and len(lines[k + 1][:below.start()].strip()) <= 2:
                codes = [below.groups()]
        if len(codes) == 1:
            return sum(map(int, codes[0])) or None
    return None


def with_source(item: dict, source: str | None) -> tuple[dict, bool]:
    """(item with any code-read dose applied, whether the brand is grounded in the source)."""
    dose = dose_code(item["brand"], source)
    updated = {**item, "doses_per_day": dose} if dose and dose in DOSE_HI else item
    return updated, grounded(item["brand"], source)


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


def to_fact(item: dict, is_grounded: bool = True) -> Fact:
    brand, brand_conf = resolve_brand(item["brand"])
    if not is_grounded:                      # model "repaired" a name the message does not print: ask
        brand_conf = min(brand_conf, CONFIRM)
    if brand is None and all(item[k] is None for k in FIELDS if k != "brand"):
        brand_conf = min(brand_conf, CONFIRM)  # unknown name with no dose, price or quantity: maybe not a medicine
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


def confirmation(fact: Fact, lang: str = "hi") -> str | None:
    t = ask(lang)
    if fact.brand_confidence < SURE and fact.brand is not None:
        return t["brand"].format(name=fact.brand.name, text=fact.brand_text)
    if fact.brand_confidence < SURE:
        return t["unclear"].format(text=fact.brand_text)
    if fact.price_confidence < SURE:
        return t["quantity"].format(name=fact.brand.name if fact.brand else fact.brand_text)
    return None


def run(items: list[dict], catalog: Catalog | None = None, source: str | None = None, lang: str = "hi") -> Result:
    """source = the user's message (or OCR text); when given, every reading is checked against it.
    lang only changes the wording of the questions; the facts and the (Hindi) card text are the same."""
    catalog = catalog or load_catalog()
    facts = tuple(to_fact(*with_source(item, source)) for item in items)
    if not facts:
        return Result(ask(lang)["none"], facts, (ask(lang)["none_short"],))
    asks = tuple(q for q in (confirmation(f, lang) for f in facts) if q) + sos_questions(items, source, lang)
    return Result(answer([to_line(f, catalog) for f in facts]), facts, asks)


SOS = re.compile(r"\bS\.?O\.?S\b|as needed|if needed|when required", re.IGNORECASE)


def sos_questions(items: list[dict], source: str | None, lang: str = "hi") -> tuple[str, ...]:
    """An 'as needed' (SOS) medicine has no fixed dose, so the monthly saving depends on how often the
    user takes it: ask instead of assuming once a day."""
    if not source:
        return ()
    asks = []
    for item in items:
        key = fold(item["brand"])
        line = next((ln for ln in source.splitlines() if key and key in fold(ln)), "")
        if item["doses_per_day"] is None and SOS.search(line):
            asks.append(ask(lang)["sos"].format(name=item["brand"]))
    return tuple(asks)


def run_raw(raw: str, catalog: Catalog | None = None, source: str | None = None) -> Result:
    """Model output -> Result. Unparseable output abstains instead of guessing."""
    try:
        return run(parse_extraction(raw), catalog, source)
    except ExtractionError as error:
        return Result("माफ़ कीजिए, बिल ठीक से पढ़ा नहीं जा सका। कृपया साफ़ फ़ोटो दोबारा भेजें।", (), (f"unreadable: {error}",))
