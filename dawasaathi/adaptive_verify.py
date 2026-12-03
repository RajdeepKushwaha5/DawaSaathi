"""Keep only the Adaptive Data rewrites whose facts did not change.

Adaptive Data rephrases each clean message (and localizes some into Hindi for India) under a Blueprint
that says "keep every brand and number". We do not trust that blindly: run 2's data showed the
enhanced completions changing a fact in 29% of rows. So the label is never Adaptive Data's answer;
it is always the original fact list, and a rewritten message is kept only when:

  1. its numbers are exactly the original's (prices, pack sizes, strengths, doses), with spoken forms
     ("chalis" = 40, "do baar" = 2) and Devanagari digits normalised. Adding, dropping or merging a
     medicine changes this set, so it also catches those;
  2. every brand in the label is still present: in English letters, or, for a Devanagari rewrite,
     its transliteration is close to the brand.

Usage: python -m dawasaathi.adaptive_verify ADAPTED.jsonl ORIGINAL.csv OUT.jsonl
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
from collections import Counter
from pathlib import Path

from indic_transliteration import sanscript

from .extract_data import EXTRACT_INSTRUCTION, HINGLISH_NUM
from .pipeline import DEVANAGARI, fold

DIGITS_HI = str.maketrans("०१२३४५६७८९", "0123456789")
SMALL = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "एक": 1, "दो": 2, "तीन": 3, "चार": 4,
         "पाँच": 5, "पांच": 5, "दस": 10, "बीस": 20, "पच्चीस": 25, "चालीस": 40, "पचास": 50, "सौ": 100}
SPOKEN = {**{w: n for n, w in HINGLISH_NUM.items() if " " not in w}, **SMALL}
NUMBER = re.compile(r"\d+(?:\.\d+)?")
WORD = re.compile(r"[a-z]+|[ऀ-ॿ]+")
TRANSLIT_MATCH = 0.7
BENGALI = re.compile(r"[ঀ-৿]")
NUMERALS = re.compile(r"[\d.]+")


def numbers(text: str) -> frozenset[float]:
    text = text.translate(DIGITS_HI).replace(",", "")
    found = {float(n) for n in NUMBER.findall(text)}
    found |= {float(SPOKEN[w]) for w in WORD.findall(text.lower()) if w in SPOKEN}
    return frozenset(found)


def latin(text: str) -> str:
    """Devanagari -> rough Latin letters, so "टेल्मा" can be compared with "Telma"."""
    return sanscript.transliterate(text, sanscript.DEVANAGARI, sanscript.ITRANS) if DEVANAGARI.search(text) else text


def brand_present(brand: str, text: str) -> bool:
    letters = fold(NUMERALS.sub("", brand))
    hay = fold(NUMERALS.sub("", text))
    if not letters or letters in hay:
        return bool(letters)
    if not DEVANAGARI.search(text):
        return False
    translit = fold(NUMERALS.sub("", latin(text)).lower())
    n = len(letters)
    best = max((difflib.SequenceMatcher(None, letters, translit[i:i + n]).ratio()
                for i in range(max(1, len(translit) - n + 1))), default=0.0)
    return best >= TRANSLIT_MATCH


def verified(original: str, completion: str, rewritten: str) -> tuple[bool, str]:
    if not rewritten or rewritten.strip() == original.strip():
        return False, "unchanged"
    if numbers(rewritten) != numbers(original):
        return False, "numbers changed"
    brands = [i["brand"] for i in json.loads(completion)["items"]]
    if not all(brand_present(b, rewritten) for b in brands):
        return False, "brand lost"
    return True, "ok"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("adapted", type=Path, help="Adaptive Data output (jsonl)")
    parser.add_argument("original", type=Path, help="the uploaded csv: id,message,completion")
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    originals = {r["id"]: r for r in csv.DictReader(args.original.open(encoding="utf-8"))}
    kept, reasons = [], Counter()
    for row in map(json.loads, args.adapted.open(encoding="utf-8")):
        source = originals.get(row.get("id", ""))         # labels come from OUR file: Adaptive Data edits its copy
        rewritten = row.get("enhanced_prompt") or ""
        if source is None:
            reasons["no original match"] += 1
            continue
        if BENGALI.search(rewritten):                      # Devanagari words with Bengali letters mixed in
            reasons["mixed script"] += 1
            continue
        ok, why = verified(source["message"], source["completion"], rewritten)
        reasons[why] += 1
        if ok:
            kind = "adaptive:localize-hi" if DEVANAGARI.search(rewritten) and not DEVANAGARI.search(source["message"]) \
                else "adaptive:rephrase"
            kept.append({"id": f"{source['id']}-ad{len(kept)}", "style": "adaptive", "source": kind,
                         "message": rewritten, "prompt": EXTRACT_INSTRUCTION + rewritten,
                         "completion": source["completion"]})
    args.out.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kept), encoding="utf-8")
    print(json.dumps({"kept": len(kept), "reasons": reasons, "by_kind": Counter(k["source"] for k in kept)}, indent=1))


if __name__ == "__main__":
    main()
