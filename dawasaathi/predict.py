"""Collect model answers through Adaption's chat API (resumable).

Usage: python -m dawasaathi.predict --input data/val.jsonl --model gemma-4-31b-it --output preds/base.jsonl --limit 100
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from dotenv import load_dotenv


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-tokens", type=int, default=900)
    parser.add_argument("--reasoning-effort", default=None,
                        help='e.g. "none" to turn thinking off on hosted reasoning models')
    args = parser.parse_args(argv)
    extra = {"reasoning_effort": args.reasoning_effort} if args.reasoning_effort else {}
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    from adaption import Adaption

    client = Adaption()
    rows = [json.loads(line) for line in args.input.open(encoding="utf-8")]
    rows = rows[: args.limit] if args.limit else rows
    args.output.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.output.exists():
        for line in args.output.open(encoding="utf-8"):
            try:
                done.add(json.loads(line)["id"])
            except (ValueError, KeyError):
                continue
    with args.output.open("a", encoding="utf-8") as handle:
        for row in rows:
            if row["id"] in done:
                continue
            for attempt in range(4):
                try:
                    reply = client.chat.completions.create(
                        model=args.model, messages=[{"role": "user", "content": row["prompt"]}],
                        max_tokens=args.max_tokens, temperature=0, **extra)
                    text = reply.choices[0].message.content or ""
                    break
                except Exception as error:  # network/rate limits: retry, then record the failure
                    if attempt == 3:
                        print(f"{row['id']}: failed: {type(error).__name__}")
                        text = None
                    time.sleep(2 ** attempt)
            if text is not None:
                handle.write(json.dumps({"id": row["id"], "prediction": text}, ensure_ascii=False) + "\n")
                handle.flush()


if __name__ == "__main__":
    main()
