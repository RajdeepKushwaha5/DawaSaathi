"""Safety-first tests for normalisation, matching and pricing. A false match is the worst bug."""

import pytest

from dawasaathi.catalog import parse_brand, parse_generic_name
from dawasaathi.normalize import Ingredient, canonical_molecule, make_product, parse_amount, products_equivalent
from dawasaathi.pricing import GST_RATE, adjusted_ceiling, is_overcharged, max_legal_price_per_unit, saving


def brand(name, pack, c1, c2=""):
    return parse_brand({"name": name, "pack_size_label": pack, "short_composition1": c1, "short_composition2": c2})


@pytest.mark.parametrize(("text", "expected"), [
    ("500mg", (500.0, "mg")), ("750mcg", (0.75, "mg")), ("1 g", (1000.0, "mg")), ("2.5 mg", (2.5, "mg")),
    ("100 IU", (100.0, "iu")), ("no strength", None),
])
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize(("name", "expected"), [
    ("Metformin Hydrochloride", ("metformin", "hydrochloride")),
    ("Amoxycillin", ("amoxicillin", "")),
    ("Potassium Clavulanate", ("clavulanic acid", "")),
    ("Acetylsalicylic acid", ("aspirin", "")),
])
def test_canonical_molecule(name, expected):
    assert canonical_molecule(name) == expected


def test_generic_name_with_two_ingredients_and_release():
    product = parse_generic_name("Metformin Hydrochloride Prolonged-release 500mg and Glimepiride 2mg Tablets IP")
    assert product.form == "tablet"
    assert product.release == "MR"
    assert [(i.molecule, i.amount) for i in product.ingredients] == [("glimepiride", 2.0), ("metformin", 500.0)]


def test_brand_matches_generic_regardless_of_order_and_counter_ion():
    generic = parse_generic_name("Telmisartan 40mg and Amlodipine 5mg Tablets IP")
    branded = brand("Telma AM Tablet", "strip of 15 tablets", "Amlodipine (5mg)", "Telmisartan (40mg)")
    assert products_equivalent(branded, generic)


@pytest.mark.parametrize(("generic_name", "label", "c1", "c2"), [
    ("Telmisartan Tablets IP 40mg", "strip of 10 tablets", "Telmisartan (40mg)", "Hydrochlorothiazide (12.5mg)"),  # extra ingredient
    ("Telmisartan Tablets IP 40mg", "strip of 10 tablets", "Telmisartan (80mg)", ""),                             # strength
    ("Metformin Hydrochloride Prolonged release Tablets IP 500 mg", "strip of 10 tablets", "Metformin (500mg)", ""),  # SR vs IR
    ("Omeprazole Capsules IP 20 mg", "strip of 10 tablets", "Omeprazole (20mg)", ""),                             # capsule vs tablet
])
def test_never_matches_a_different_product(generic_name, label, c1, c2):
    generic = parse_generic_name(generic_name)
    branded = brand("Some Brand Tablet", label, c1, c2)
    assert not products_equivalent(branded, generic)


def test_salt_sensitive_molecules_need_the_same_salt():
    a = make_product([Ingredient("metoprolol", "succinate", 25.0, "mg")], "tablet", "MR")
    b = make_product([Ingredient("metoprolol", "tartrate", 25.0, "mg")], "tablet", "MR")
    c = make_product([Ingredient("metoprolol", "", 25.0, "mg")], "tablet", "MR")
    assert not products_equivalent(a, b)
    assert not products_equivalent(a, c)


def test_unknown_strength_or_form_cannot_be_parsed():
    assert brand("Angip Plus Tablet", "strip of 10 tablets", "Nimesulide (NA)", "Paracetamol (NA)") is None
    assert brand("Zenmox 125 Dry Syrup", "bottle of 60 ml Dry Syrup", "Amoxycillin (125mg/5ml)") is None


def test_pantoprazole_tablets_are_treated_as_gastro_resistant():
    assert brand("PAN 40 Tablet", "strip of 15 tablets", "Pantoprazole (40mg)").release == "EC"


def test_ceiling_adjustment_and_overcharge():
    assert adjusted_ceiling(1.0, 2022) == 1.0
    assert adjusted_ceiling(1.0, 2026) == pytest.approx(1.1212182 * 1.0000551 * 1.0174028 * 1.0064956)
    limit = max_legal_price_per_unit(1.0)
    assert limit == pytest.approx(adjusted_ceiling(1.0) * (1 + GST_RATE))
    assert not is_overcharged(limit, 1.0)               # at the limit: fine
    assert not is_overcharged(limit * 1.01, 1.0)        # within rounding tolerance
    assert is_overcharged(limit * 1.10, 1.0)


def test_saving_arithmetic():
    result = saving(8.2, 1.24, units_per_day=1)
    assert result["monthly_saving"] == pytest.approx(208.8)
    assert result["yearly_saving"] == pytest.approx(2505.6)
    assert saving(1.0, 2.0)["monthly_saving"] < 0       # generic costlier: reported honestly
