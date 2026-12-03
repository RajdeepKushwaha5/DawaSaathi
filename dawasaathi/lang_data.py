"""Ten more Indian languages, through Adaptive Data Localize/Translate and our fact verifier.

Adaptive Data localizes clean messages into Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada,
Malayalam and Punjabi (Localize, IN) and Odia and Urdu (Translate; Localize does not support them for
India). Every localized row is kept only if adaptive_verify.check() passes: same numbers (native digits
normalised), every brand present (English letters or transliteration), and no script other than the
target language's. Labels are always our original facts, never Adaptive Data's.

  train   data/lang/train_verified.jsonl        rows for run 5 (localized training messages)
  test    kaggle/eval-inputs/val_lang_inputs.jsonl  the 300 held-out validation messages, localized;
          ids are "<val id>@<lang>" so the existing reference answers score them exactly

Usage:
  python -m dawasaathi.lang_data download KEY OUT.jsonl     (KEY from adaption_state.json)
  python -m dawasaathi.lang_data test   ADAPTED_VAL.jsonl
  python -m dawasaathi.lang_data train  ADAPTED_TRAIN.jsonl
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import tarfile
from collections import Counter
from pathlib import Path

from .adaptive_verify import check, target_script
from .dataset import short_name
from .extract_data import EXTRACT_INSTRUCTION

USER_MARK = "\n\nUSER:\n"
VAL = Path("data/val.jsonl")
TRAIN_CSV = Path("data/adapt4/clean_messages.csv")
TEST_OUT = Path("kaggle/eval-inputs/val_lang_inputs.jsonl")
TRAIN_OUT = Path("data/lang/train_verified.jsonl")


def download(dataset_id: str, out: Path) -> int:
    import zstandard
    from adaption import Adaption
    with Adaption().datasets.with_streaming_response.download(dataset_id, file_format="jsonl") as r:
        data = r.read()
    try:
        data = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(data)).read()
    except zstandard.ZstdError:
        pass
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            data = t.extractfile(next(n for n in t.getnames() if n.endswith(".jsonl"))).read()
    except tarfile.ReadError:
        pass
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return len(data.splitlines())


def language(row: dict) -> str | None:
    code = row.get("target_language_code") or "original"
    return None if code == "original" else code.split("-")[0].lower()


VARIANTS = {"latin": "enhanced_completion",   # Blueprint followed: brands kept in English letters
            "native": "message"}               # plain translation: brands written in the local script


def verify_rows(adapted: Path, originals: dict[str, tuple[str, list[str]]]) -> tuple[list[tuple[dict, str, str, str]], Counter]:
    """(row, lang, variant, text) for every localized text that passes, plus reasons per (lang, variant, why)."""
    kept, reasons = [], Counter()
    for row in map(json.loads, adapted.open(encoding="utf-8")):
        lang = language(row)
        if lang is None or row.get("id") not in originals:
            continue
        message, brands = originals[row["id"]]
        for variant, column in VARIANTS.items():
            text = (row.get(column) or "").strip()
            ok, why = check(message, brands, text, {target_script(lang)} - {None}, target_script(lang))
            reasons[(lang, variant, why)] += 1
            if ok:
                kept.append((row, lang, variant, text))
    return kept, reasons


def summary(reasons: Counter) -> dict:
    keys = sorted({(lang, variant) for lang, variant, _ in reasons})
    return {f"{lang}/{variant}": {why: n for (l, v, why), n in reasons.items() if (l, v) == (lang, variant)}
            for lang, variant in keys}


def build_test(adapted: Path) -> None:
    refs = [json.loads(line) for line in VAL.open(encoding="utf-8")]
    originals = {r["id"]: (r["prompt"].split(USER_MARK, 1)[1], [short_name(e["brand"]) for e in r["expected"]]) for r in refs}
    kept, reasons = verify_rows(adapted, originals)
    TEST_OUT.write_text("".join(json.dumps({"id": f"{row['id']}@{lang}-{variant}", "prompt": EXTRACT_INSTRUCTION + text},
                                           ensure_ascii=False) + "\n" for row, lang, variant, text in kept), encoding="utf-8")
    report(kept, reasons)


def report(kept: list, reasons: Counter) -> None:
    print(json.dumps({"kept": len(kept), "per_language": Counter(f"{lang}/{variant}" for _, lang, variant, _ in kept),
                      "reasons": summary(reasons)}, ensure_ascii=False, indent=1))


def build_train(adapted: Path) -> None:
    rows = list(csv.DictReader(TRAIN_CSV.open(encoding="utf-8")))
    labels = {r["id"]: r["completion"] for r in rows}
    originals = {r["id"]: (r["message"], [i["brand"] for i in json.loads(r["completion"])["items"]]) for r in rows}
    kept, reasons = verify_rows(adapted, originals)
    TRAIN_OUT.parent.mkdir(parents=True, exist_ok=True)
    TRAIN_OUT.write_text("".join(json.dumps({"id": f"{row['id']}-{lang}-{variant}", "style": "adaptive",
                                             "source": f"adaptive:localize-{lang}-{variant}", "message": text,
                                             "prompt": EXTRACT_INSTRUCTION + text, "completion": labels[row["id"]]},
                                            ensure_ascii=False) + "\n" for row, lang, variant, text in kept), encoding="utf-8")
    report(kept, reasons)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("download", "test", "train"))
    parser.add_argument("args", nargs="+")
    a = parser.parse_args(argv)
    if a.command == "download":
        key, out = a.args
        did = json.load(open("adaption_state.json"))[key]
        print(download(did, Path(out)), "rows ->", out)
    elif a.command == "test":
        build_test(Path(a.args[0]))
    else:
        build_train(Path(a.args[0]))


if __name__ == "__main__":
    main()
