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
from .pipeline import fold

SCRIPTS = {  # name: (Unicode range, indic_transliteration scheme or None)
    "Deva": ("ऀ-ॿ", sanscript.DEVANAGARI), "Beng": ("ঀ-৿", sanscript.BENGALI),
    "Guru": ("਀-੿", sanscript.GURMUKHI), "Gujr": ("઀-૿", sanscript.GUJARATI),
    "Orya": ("଀-୿", sanscript.ORIYA), "Taml": ("஀-௿", sanscript.TAMIL),
    "Telu": ("ఀ-౿", sanscript.TELUGU), "Knda": ("ಀ-೿", sanscript.KANNADA),
    "Mlym": ("ഀ-ൿ", sanscript.MALAYALAM), "Arab": ("؀-ۿݐ-ݿ", None),
}
SCRIPT_RE = {name: re.compile(f"[{rng}]") for name, (rng, _) in SCRIPTS.items()}
LANG_SCRIPT = {"hi": "Deva", "mr": "Deva", "bn": "Beng", "pa": "Guru", "gu": "Gujr", "or": "Orya", "ta": "Taml",
               "te": "Telu", "kn": "Knda", "ml": "Mlym", "ur": "Arab"}
ZERO_DIGITS = (0x0966, 0x09E6, 0x0A66, 0x0AE6, 0x0B66, 0x0BE6, 0x0C66, 0x0CE6, 0x0D66, 0x0660, 0x06F0)  # each script's "0"
NATIVE_DIGITS = {zero + k: str(k) for zero in ZERO_DIGITS for k in range(10)}
SMALL = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "एक": 1, "दो": 2, "तीन": 3, "चार": 4,
         "पाँच": 5, "पांच": 5, "दस": 10, "बीस": 20, "पच्चीस": 25, "चालीस": 40, "पचास": 50, "सौ": 100}
SMALL |= {"एकदा": 1, "दोनदा": 2, "तीनदा": 3, "चारदा": 4}                                 # Marathi
SPOKEN = {**{w: n for n, w in HINGLISH_NUM.items() if " " not in w}, **SMALL}
NATIVE_WORDS = {  # dose and count words 1-4, as translations write them ("twice a day" -> a word, not "2")
    "bn": {"একবার": 1, "এক": 1, "দুবার": 2, "দুই": 2, "তিনবার": 3, "তিন": 3, "চারবার": 4, "চার": 4},
    "gu": {"એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4},
    "pa": {"ਇੱਕ": 1, "ਦੋ": 2, "ਤਿੰਨ": 3, "ਚਾਰ": 4},
    "or": {"ଥରେ": 1, "ଏକ": 1, "ଦୁଇ": 2, "ତିନି": 3, "ଚାରି": 4},
    "ta": {"ஒருமுறை": 1, "ஒரு": 1, "இருமுறை": 2, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4},
    "te": {"ఒకసారి": 1, "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4},
    "kn": {"ಒಮ್ಮೆ": 1, "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4},
    "ml": {"ഒരിക്കൽ": 1, "ഒരു": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4},
    "ur": {"ایک": 1, "دو": 2, "تین": 3, "چار": 4},
}
AGGLUTINATIVE = {"ta", "te", "kn", "ml"}          # suffixes attach to the number word: match by prefix
TOKEN_SPLIT = re.compile(r"[\s,;:।॥.()\-/|]+")
DANDA = {0x0964: None, 0x0965: None}            # "।" "॥" are shared by many Indian scripts
NUMBER = re.compile(r"\d+(?:\.\d+)?")
WORD = re.compile(r"[a-z]+|[ऀ-ॿ]+")
TRANSLIT_MATCH = 0.7
NUMERALS = re.compile(r"[\d.]+")


def scripts_in(text: str) -> set[str]:
    text = text.translate(DANDA)
    return {name for name, rx in SCRIPT_RE.items() if rx.search(text)}


def native_numbers(text: str) -> set[float]:
    found = set()
    for token in TOKEN_SPLIT.split(text):
        for lang, words in NATIVE_WORDS.items():
            for word, n in words.items():
                if token == word or (lang in AGGLUTINATIVE and len(word) >= 3 and token.startswith(word)):
                    found.add(float(n))
    return found


def target_script(language_code: str | None) -> str | None:
    """'bn-Beng-IN' -> 'Beng'; 'original' -> None."""
    code = (language_code or "").split("-")[0].lower()
    return LANG_SCRIPT.get(code)


def numbers(text: str) -> frozenset[float]:
    text = text.translate(NATIVE_DIGITS).replace(",", "")
    found = {float(n) for n in NUMBER.findall(text)}
    found |= {float(SPOKEN[w]) for w in WORD.findall(text.lower()) if w in SPOKEN}
    return frozenset(found | native_numbers(text))


def latin(text: str) -> str:
    """Indian-script text -> rough Latin letters, so "টেলমা" or "टेल्मा" can be compared with "Telma"."""
    for name in scripts_in(text):
        scheme = SCRIPTS[name][1]
        if scheme is not None:
            text = sanscript.transliterate(text, scheme, sanscript.ITRANS)
    return text


def brand_present(brand: str, text: str) -> bool:
    letters = fold(NUMERALS.sub("", brand))
    hay = fold(NUMERALS.sub("", text))
    if not letters or letters in hay:
        return bool(letters)
    if not scripts_in(text) - {"Arab"}:
        return False
    translit = fold(NUMERALS.sub("", latin(text)).lower())
    n = len(letters)
    best = max((difflib.SequenceMatcher(None, letters, translit[i:i + n]).ratio()
                for i in range(max(1, len(translit) - n + 1))), default=0.0)
    return best >= TRANSLIT_MATCH


def check(original: str, brands: list[str], rewritten: str, allowed_scripts: set[str] | None = None,
          required_script: str | None = None) -> tuple[bool, str]:
    """allowed_scripts: Indian scripts the rewrite may use (the original's plus the target language's).
    required_script: a translation must actually be in its target language's script."""
    if not rewritten or rewritten.strip() == original.strip():
        return False, "unchanged"
    if required_script and required_script not in scripts_in(rewritten):
        return False, "wrong language"
    allowed = scripts_in(original) | (allowed_scripts or set())
    if scripts_in(rewritten) - allowed:
        return False, "mixed script"
    if numbers(rewritten) != numbers(original):
        return False, "numbers changed"
    if not all(brand_present(b, rewritten) for b in brands):
        return False, "brand lost"
    return True, "ok"


def verified(original: str, completion: str, rewritten: str, language_code: str | None = None) -> tuple[bool, str]:
    script = target_script(language_code) or ("Deva" if language_code is None else None)
    brands = [i["brand"] for i in json.loads(completion)["items"]]
    return check(original, brands, rewritten, {script} if script else set(), target_script(language_code))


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
        code = row.get("target_language_code")
        ok, why = verified(source["message"], source["completion"], rewritten,
                           code if code and code != "original" else None)   # untagged rewrites may use Hindi script (run 4)
        reasons[why] += 1
        if ok:
            lang = (code or "original").split("-")[0]
            kind = "adaptive:rephrase" if lang == "original" else f"adaptive:localize-{lang}"
            kept.append({"id": f"{source['id']}-ad{len(kept)}", "style": "adaptive", "source": kind,
                         "message": rewritten, "prompt": EXTRACT_INSTRUCTION + rewritten,
                         "completion": source["completion"]})
    args.out.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kept), encoding="utf-8")
    print(json.dumps({"kept": len(kept), "reasons": reasons, "by_kind": Counter(k["source"] for k in kept)}, indent=1))


if __name__ == "__main__":
    main()
