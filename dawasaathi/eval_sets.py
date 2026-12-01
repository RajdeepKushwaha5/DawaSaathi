"""Extra evaluation sets for the reader (inputs only; references stay the end-to-end rows).

  val300            all 300 end-to-end validation messages
  val300_noisy      the same messages with OCR/typo noise (facts unchanged): 0<->O, l<->1, rn<->m,
                    dropped/doubled letters, glued strengths, case flips. Real bill photos look like this.
  val300_fewshot    base-model prompting baseline: the instruction plus 4 worked examples (one per style)

Usage: python -m dawasaathi.eval_sets --out kaggle/eval-inputs
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from .extract_data import EXTRACT_INSTRUCTION

PROTECTED = {"od", "bd", "tds", "bid", "tid", "hs", "sos", "rs", "x", "tab", "sr", "mr", "md", "dt", "mg", "mcg"}
OCR_SWAPS = [("o", "0"), ("O", "0"), ("l", "1"), ("I", "1"), ("i", "l"), ("S", "5"), ("B", "8"),
             ("rn", "m"), ("m", "rn"), ("e", "c"), ("a", "o"), ("u", "v")]
NOISE_RATE = 0.25
USER_MARK = "\n\nUSER:\n"


def corrupt_token(token: str, rng: random.Random) -> str:
    if len(token) < 4 or not token.isalpha() or token.lower() in PROTECTED:
        return token
    kind = rng.random()
    if kind < 0.55:
        options = [(a, b) for a, b in OCR_SWAPS if a in token]
        if options:
            a, b = rng.choice(options)
            i = rng.choice([m.start() for m in re.finditer(re.escape(a), token)])
            return token[:i] + b + token[i + len(a):]
    if kind < 0.75:
        i = rng.randrange(1, len(token) - 1)
        return token[:i] + token[i + 1:]                      # dropped letter
    if kind < 0.9:
        i = rng.randrange(len(token))
        return token[:i] + token[i] + token[i:]               # doubled letter
    return token.swapcase()


def add_noise(message: str, rng: random.Random) -> str:
    def repl(m: re.Match) -> str:
        return corrupt_token(m.group(0), rng) if rng.random() < NOISE_RATE else m.group(0)
    noisy = re.sub(r"[A-Za-z]+", repl, message)
    return re.sub(r"([A-Za-z]{3,}) (\d{1,4})\b", lambda m: m.group(1) + m.group(2) if rng.random() < 0.3 else m.group(0), noisy)


def fewshot_prefix(train_rows: list[dict]) -> str:
    picked, seen = [], set()
    for row in train_rows:
        if row["style"] not in seen and row["style"] != "negative" and len(row["completion"]) < 400:
            seen.add(row["style"])
            picked.append(row)
    shots = "\n\n".join(f"EXAMPLE {k}\nUSER:\n{r['message']}\nOUTPUT:\n{r['completion']}" for k, r in enumerate(picked, 1))
    return EXTRACT_INSTRUCTION[: -len(USER_MARK)] + "\n\n" + shots


def build(val_path: Path, train_path: Path, out: Path, seed: int = 5) -> None:
    refs = [json.loads(line) for line in val_path.open(encoding="utf-8")]
    train = [json.loads(line) for line in train_path.open(encoding="utf-8")]
    prefix = fewshot_prefix(train)
    rng = random.Random(seed)
    sets = {"val300_inputs.jsonl": [], "val300_noisy_inputs.jsonl": [], "val300_fewshot_inputs.jsonl": []}
    for r in refs:
        msg = r["prompt"].split(USER_MARK, 1)[1]
        sets["val300_inputs.jsonl"].append({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + msg})
        sets["val300_noisy_inputs.jsonl"].append({"id": r["id"], "prompt": EXTRACT_INSTRUCTION + add_noise(msg, rng)})
        sets["val300_fewshot_inputs.jsonl"].append({"id": r["id"], "prompt": prefix + USER_MARK + msg})
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in sets.items():
        (out / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        print(f"{name}: {len(rows)}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--val", type=Path, default=Path("data/val.jsonl"))
    parser.add_argument("--train", type=Path, default=Path("data/extract3k/train.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("kaggle/eval-inputs"))
    args = parser.parse_args(argv)
    build(args.val, args.train, args.out)


if __name__ == "__main__":
    main()
