"""Real-world impact on real invoices: what the rules engine finds when the bill is read correctly.

Runs on the hand labels of every real invoice (dev, held-out and blind; 134 bills), so the numbers show the
value of a correct reading, not any model's accuracy. For each tablet or capsule line it reports whether an
identical Jan Aushadhi generic exists (same salt, strength, form, release) and how much cheaper it is:
  - against the price the chemist paid (the line amount on these distributor invoices: conservative), and
  - against the brand's listed price in the public brand list (closer to what a patient pays at the counter).

Usage: python -m dawasaathi.impact   (writes results/impact.json)
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

from .bills_eval import SETS
from .engine import MATCH, check, load_catalog
from .pipeline import resolve_brand, unit_price


def _percent(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    return {"n": len(values), "median_percent_cheaper": round(statistics.median(values), 1),
            "share_at_least_50_percent_cheaper": round(sum(v >= 50 for v in values) / len(values), 3)}


def main(out: Path = Path("results/impact.json")) -> None:
    catalog = load_catalog()
    lines = resolved = with_generic = overcharged = bills = 0
    vs_paid, vs_listed = [], []
    for labels_path, _, _ in SETS.values():
        if not labels_path.exists():
            continue
        for label in map(json.loads, labels_path.open(encoding="utf-8")):
            bills += 1
            for gold in label["required"]:
                lines += 1
                brand, _ = resolve_brand(gold["brand"])
                if brand is None:
                    continue
                resolved += 1
                listed = check(brand.product, brand.name, round(brand.price_per_unit, 2), 1, catalog)
                if listed.generic is None:
                    continue
                with_generic += 1
                if listed.status == MATCH:
                    vs_listed.append(listed.savings["percent"])
                item = {"brand": gold["brand"], "pack_size": gold["pack"], "strips": gold["qty"], "units": None,
                        "amount": (gold["amounts"] or [None])[-1], "doses_per_day": None}
                paid, *_ = unit_price(item, brand)
                if paid is None:
                    continue
                verdict = check(brand.product, brand.name, paid, 1, catalog)
                vs_paid.append(verdict.savings["percent"])
                overcharged += verdict.overcharged
    report = {"bills": bills, "tablet_lines": lines, "brand_recognised": resolved,
              "identical_jan_aushadhi_generic": with_generic,
              "cheaper_than_listed_price": _percent(vs_listed),
              "cheaper_than_price_chemist_paid": _percent([v for v in vs_paid if v > 0]),
              "lines_priced_from_bill": len(vs_paid),
              "chemist_paid_above_nppa_ceiling": overcharged}
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
