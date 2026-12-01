"""The bill-check engine: one brand line in, a verified verdict out.

This is the ground truth for training data and evaluation. It never guesses:
anything it cannot verify exactly is reported as such.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache

from .catalog import BrandItem, CeilingPrice, GenericItem, load_brands, load_ceiling_prices, load_generics
from .normalize import Product
from .pricing import is_overcharged, max_legal_price_per_unit, saving

MATCH = "exact_generic"
NO_MATCH = "no_exact_generic"
GENERIC_NOT_CHEAPER = "generic_not_cheaper"
CANNOT_VERIFY = "cannot_verify"


@dataclass(frozen=True)
class Verdict:
    status: str
    brand: str
    generic: GenericItem | None = None
    savings: dict = field(default_factory=dict)
    max_legal_per_unit: float | None = None
    overcharged: bool = False
    ceiling_source: str = ""


@dataclass
class Catalog:
    generics_by_key: dict[tuple, list[GenericItem]]
    ceilings_by_key: dict[tuple, CeilingPrice]
    brands_by_name: dict[str, BrandItem]


@lru_cache(maxsize=1)
def load_catalog() -> Catalog:
    generics, _ = load_generics()
    ceilings, _ = load_ceiling_prices()
    brands, _ = load_brands()
    by_key: dict[tuple, list[GenericItem]] = defaultdict(list)
    for item in generics:
        by_key[item.product.key].append(item)
    for items in by_key.values():
        items.sort(key=lambda i: i.price_per_unit)
    return Catalog(
        generics_by_key=dict(by_key),
        ceilings_by_key={c.product.key: c for c in ceilings},
        brands_by_name={b.name.lower(): b for b in brands},
    )


def check(product: Product | None, brand_name: str, paid_per_unit: float,
          units_per_day: float = 1.0, catalog: Catalog | None = None) -> Verdict:
    """Verdict for one medicine: exact generic + savings, and NPPA ceiling check."""
    catalog = catalog or load_catalog()
    if product is None or not product.form:
        return Verdict(CANNOT_VERIFY, brand_name)

    ceiling = catalog.ceilings_by_key.get(product.key)
    legal = round(max_legal_price_per_unit(ceiling.ceiling_per_unit), 4) if ceiling else None
    overcharged = bool(ceiling and is_overcharged(paid_per_unit, ceiling.ceiling_per_unit))
    source = f"NPPA {ceiling.notification}" if ceiling else ""

    options = catalog.generics_by_key.get(product.key, [])
    if not options:
        return Verdict(NO_MATCH, brand_name, max_legal_per_unit=legal, overcharged=overcharged, ceiling_source=source)
    cheapest = options[0]
    money = saving(paid_per_unit, cheapest.price_per_unit, units_per_day)
    status = MATCH if money["monthly_saving"] > 0 else GENERIC_NOT_CHEAPER
    return Verdict(status, brand_name, cheapest, money, legal, overcharged, source)


def check_brand(brand_name: str, paid_per_unit: float | None = None, units_per_day: float = 1.0) -> Verdict:
    """Look a brand up by exact name; use its listed price unless the bill gives one."""
    catalog = load_catalog()
    brand = catalog.brands_by_name.get(brand_name.strip().lower())
    if brand is None:
        return Verdict(CANNOT_VERIFY, brand_name)
    price = brand.price_per_unit if paid_per_unit is None else paid_per_unit
    return check(brand.product, brand.name, price, units_per_day, catalog)
