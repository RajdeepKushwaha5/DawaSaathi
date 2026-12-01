"""Normalise medicine compositions so that two products can be compared exactly.

Safety principle: when in doubt, do NOT normalise two things into the same key.
A missed match costs a saving; a false match can hurt a patient.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Spelling variants that name the same molecule (INN vs BAN/IP spellings).
SYNONYMS = {
    "amoxycillin": "amoxicillin", "acetaminophen": "paracetamol", "frusemide": "furosemide",
    "glyburide": "glibenclamide", "levothyroxine": "thyroxine", "cephalexin": "cefalexin",
    "cefuroxime axetil": "cefuroxime", "salbutamol sulphate": "salbutamol", "albuterol": "salbutamol",
    "valproic acid": "valproate", "sodium valproate": "valproate", "lignocaine": "lidocaine",
    "adrenaline": "epinephrine", "noradrenaline": "norepinephrine", "rifampin": "rifampicin",
    "methylcobalamine": "methylcobalamin", "vitamin b12": "methylcobalamin",
    "clavulanate": "clavulanic acid", "potassium clavulanate": "clavulanic acid",
    "diluted potassium clavulanate": "clavulanic acid", "esomeprazole magnesium": "esomeprazole",
    "acetylsalicylic acid": "aspirin",
}

# Molecules whose tablets are always gastro-resistant, so an unlabelled tablet is EC.
INHERENTLY_EC_TABLETS = {"pantoprazole", "rabeprazole", "esomeprazole"}

# Counter-ions that do not change which medicine it is when only ONE side states them
# (e.g. "Metformin" on a brand label vs "Metformin Hydrochloride" in the catalogue).
COUNTER_IONS = (
    "hydrochloride", "hcl", "sodium", "potassium", "calcium", "magnesium", "besilate", "besylate",
    "maleate", "fumarate", "tartrate", "succinate", "mesylate", "mesilate", "citrate", "sulphate",
    "sulfate", "phosphate", "bromide", "acetate", "dihydrate", "monohydrate", "trihydrate",
    "medoxomil", "disoproxil", "proxetil", "axetil", "dipropionate", "propionate", "furoate",
    "bitartrate", "hyclate", "lactate", "gluconate", "carbonate", "oxalate", "hydrobromide",
)
# Molecules whose salt form changes the product (different release/strength meaning).
# For these, differing explicit counter-ions are never equivalent.
SALT_SENSITIVE = {"metoprolol", "diclofenac", "tenofovir", "iron", "ferrous"}

RELEASE_PATTERNS = {
    "MR": r"\b(sr|er|xr|xl|cr|pr|mr|od|sustained[- ]release|extended[- ]release|prolonged[- ]release|"
          r"controlled[- ]release|modified[- ]release|retard|long acting)\b",
    "EC": r"\b(ec|enteric[- ]coated|gastro[- ]resistant|delayed[- ]release|dr)\b",
    "DT": r"\b(dt|dispersible)\b",
    "ODT": r"\b(odt|orally disintegrating|mouth dissolving|md)\b",
    "CHEW": r"\b(chewable)\b",
}
FORM_PATTERNS = {"tablet": r"\btab(let)?s?\b", "capsule": r"\bcap(sule)?s?\b"}

STRENGTH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|ug|g|gm|iu)\b", re.IGNORECASE)
UNIT_TO_MG = {"mg": 1.0, "mcg": 0.001, "µg": 0.001, "ug": 0.001, "g": 1000.0, "gm": 1000.0}


@dataclass(frozen=True)
class Ingredient:
    molecule: str          # canonical molecule name, counter-ion removed
    counter_ion: str       # "" if not stated
    amount: float          # in mg, or IU when unit == "iu"
    unit: str              # "mg" or "iu"


@dataclass(frozen=True)
class Product:
    ingredients: tuple[Ingredient, ...]   # sorted, so order never matters
    form: str                             # "tablet" | "capsule" | "" (unknown/other)
    release: str                          # "IR" | "MR" | "EC" | "DT" | "ODT" | "CHEW"

    @property
    def key(self) -> tuple:
        return (self.form, self.release, tuple((i.molecule, i.amount, i.unit) for i in self.ingredients))


def canonical_molecule(name: str) -> tuple[str, str]:
    """'Metformin Hydrochloride' -> ('metformin', 'hydrochloride')."""
    text = re.sub(r"\(.*?\)", " ", name.lower())
    text = re.sub(r"[^a-z0-9 \-]", " ", text)
    text = re.sub(r"\b(ip|bp|usp|ph eur)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = SYNONYMS.get(text, text)
    words = text.split()
    ions = [w for w in words if w in COUNTER_IONS]
    base = " ".join(w for w in words if w not in COUNTER_IONS).strip()
    base = SYNONYMS.get(base, base)
    return base, " ".join(ions)


def parse_amount(text: str) -> tuple[float, str] | None:
    """'500mg' -> (500.0, 'mg'); '750mcg' -> (0.75, 'mg'); '100 IU' -> (100.0, 'iu')."""
    match = STRENGTH_RE.search(text)
    if not match:
        return None
    value, unit = float(match.group(1)), match.group(2).lower()
    if unit == "iu":
        return value, "iu"
    return round(value * UNIT_TO_MG[unit], 6), "mg"


def detect_release(text: str) -> str:
    lowered = text.lower()
    for name, pattern in RELEASE_PATTERNS.items():
        if re.search(pattern, lowered):
            return name
    return "IR"


def detect_form(text: str) -> str:
    lowered = text.lower()
    hits = [name for name, pattern in FORM_PATTERNS.items() if re.search(pattern, lowered)]
    return hits[0] if len(hits) == 1 else ""


def ingredients_equivalent(a: Ingredient, b: Ingredient) -> bool:
    """Same molecule, same amount and unit; counter-ions must not contradict."""
    if (a.molecule, a.amount, a.unit) != (b.molecule, b.amount, b.unit):
        return False
    if a.counter_ion and b.counter_ion and a.counter_ion != b.counter_ion:
        return False
    if a.molecule in SALT_SENSITIVE and a.counter_ion != b.counter_ion:
        return False
    return True


def products_equivalent(a: Product, b: Product) -> bool:
    """Exact match or nothing: same form, same release, same set of ingredients."""
    if not a.form or not b.form or a.form != b.form or a.release != b.release:
        return False
    if len(a.ingredients) != len(b.ingredients):
        return False
    return all(ingredients_equivalent(x, y) for x, y in zip(a.ingredients, b.ingredients))


def make_product(ingredients: list[Ingredient], form: str, release: str) -> Product:
    ordered = tuple(sorted(ingredients, key=lambda i: (i.molecule, i.amount)))
    if (form == "tablet" and release == "IR" and len(ordered) == 1
            and ordered[0].molecule in INHERENTLY_EC_TABLETS):
        release = "EC"
    return Product(ordered, form, release)
