"""Price rules: NPPA ceiling adjustments, GST, and savings arithmetic.

All money is in rupees, rounded only for display. Every constant below cites its source.
"""

from __future__ import annotations

# DPCO 2013 para 16: ceiling prices are revised every 1 April by the change in the wholesale
# price index (WPI). The compendium is "as on 10.08.2022", so the April 2023-2026 revisions apply.
# VERIFY against the NPPA S.O. notifications before publishing numbers.
WPI_REVISIONS = {
    2023: 0.1212182,   # +12.12182% (S.O. number: to verify)
    2024: 0.0000551,   # +0.00551%  (S.O. number: to verify)
    2025: 0.0174028,   # +1.74028%  (S.O. 1487(E), 27.03.2025)
    2026: 0.0064956,   # +0.64956%  (S.O. number: to verify)
}

# Ceiling prices exclude GST (DPCO para 14). GST on most medicines: 5% (GST rationalisation,
# effective 22.09.2025). VERIFY for specific products.
GST_RATE = 0.05

# Tolerance before calling something "overcharged", to avoid false accusations from rounding.
OVERCHARGE_TOLERANCE = 0.02


def adjusted_ceiling(ceiling_2022: float, through_year: int = 2026) -> float:
    """Apply the April WPI revisions from 2023 up to through_year."""
    value = ceiling_2022
    for year in sorted(WPI_REVISIONS):
        if year <= through_year:
            value *= 1 + WPI_REVISIONS[year]
    return value


def max_legal_price_per_unit(ceiling_2022: float, through_year: int = 2026) -> float:
    return adjusted_ceiling(ceiling_2022, through_year) * (1 + GST_RATE)


def is_overcharged(charged_per_unit: float, ceiling_2022: float, through_year: int = 2026) -> bool:
    limit = max_legal_price_per_unit(ceiling_2022, through_year)
    return charged_per_unit > limit * (1 + OVERCHARGE_TOLERANCE)


def monthly_cost(price_per_unit: float, units_per_day: float, days: int = 30) -> float:
    return price_per_unit * units_per_day * days


def saving(brand_per_unit: float, generic_per_unit: float, units_per_day: float = 1.0, days: int = 30) -> dict:
    """Savings for the same number of units. Negative means the generic costs more."""
    brand = monthly_cost(brand_per_unit, units_per_day, days)
    generic = monthly_cost(generic_per_unit, units_per_day, days)
    diff = brand - generic
    return {
        "brand_monthly": round(brand, 2),
        "generic_monthly": round(generic, 2),
        "monthly_saving": round(diff, 2),
        "yearly_saving": round(diff * 12, 2),
        "percent": round(100 * diff / brand, 1) if brand else 0.0,
    }
