"""Results report: every system on the same examples, with 95% bootstrap intervals and per-style slices.

Writes results/results.json and results/RESULTS.md. Systems whose prediction files are missing are skipped.
Usage: python -m dawasaathi.report
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from .evaluate import score_example
from .neuro_eval import example_correct
from .pipeline import run_raw

BOOTSTRAPS = 1000
USER_MARK = "\n\nUSER:\n"
OUTCOMES = ("correct", "asked", "wrong")


def outcome(ref: dict, text: str, asked: bool) -> str:
    if asked:
        return "asked"
    return "correct" if example_correct(ref, text, score_example(ref, text), need_safety=False) else "wrong"


INPUTS = Path("kaggle/eval-inputs")
SET_INPUTS = {"val_photo_b_v5": "val_photo_b_v5_inputs.jsonl", "val_photo_v5": "val_photo_v5_inputs.jsonl",
              "val300_noisy": "val300_noisy_inputs.jsonl", "val300_fewshot": "val300_inputs.jsonl",
              "val300": "val300_inputs.jsonl", "val_photo_b": "val_photo_b_inputs.jsonl",
              "val_photo": "val_photo_inputs.jsonl", "val_pdf": "val_pdf_inputs.jsonl",
              "challenge": "challenge_inputs.jsonl"}


def sources(pred_path: Path) -> dict[str, str]:
    """The message each prediction was read from (what the user sent, or the OCR text)."""
    name = next((v for k, v in SET_INPUTS.items() if pred_path.stem.endswith(k)), None)
    if name is None or not (INPUTS / name).exists():
        return {}
    rows = map(json.loads, (INPUTS / name).open(encoding="utf-8"))
    return {r["id"]: r["prompt"].rsplit(USER_MARK, 1)[1] for r in rows}


def outcomes(refs: dict, pred_path: Path, mode: str, grounded: bool = True) -> dict[str, str]:
    result = {}
    source = sources(pred_path) if grounded else {}
    for p in map(json.loads, pred_path.open(encoding="utf-8")):
        if p["id"] not in refs:
            continue
        if mode == "neuro":
            r = run_raw(p["prediction"], source=source.get(p["id"]))
            result[p["id"]] = outcome(refs[p["id"]], r.text, not r.certain)
        else:
            result[p["id"]] = outcome(refs[p["id"]], p["prediction"] or "", False)
    return result


def rates(values: list[str]) -> dict[str, float]:
    n = len(values)
    return {k: 100 * values.count(k) / n for k in OUTCOMES}


def interval(values: list[str], key: str, rng: random.Random) -> tuple[float, float]:
    samples = sorted(rates([rng.choice(values) for _ in values])[key] for _ in range(BOOTSTRAPS))
    return samples[int(0.025 * BOOTSTRAPS)], samples[int(0.975 * BOOTSTRAPS) - 1]


def summarize(refs: dict, outs: dict[str, str], seed: int = 0) -> dict:
    rng = random.Random(seed)
    values = list(outs.values())
    summary = {"n": len(values)}
    for key in OUTCOMES:
        lo, hi = interval(values, key, rng)
        summary[key] = {"pct": round(rates(values)[key], 1), "ci95": [round(lo, 1), round(hi, 1)]}
    by_style: dict[str, list[str]] = {}
    for i, o in outs.items():
        by_style.setdefault(refs[i]["style"], []).append(o)
    summary["by_style"] = {s: {"n": len(v), **{k: round(x, 1) for k, x in rates(v).items()}} for s, v in sorted(by_style.items())}
    return summary


VAL, CHALLENGE = "data/val.jsonl", "data/challenge.jsonl"
SYSTEMS = [  # (label, reference file, prediction file, mode)
    ("Gemma-4-31B end-to-end (base)", VAL, "preds/base_gemma4_31b.jsonl", "e2e"),
    ("Gemma-4-31B reader + engine (base)", VAL, "preds/neuro_base_val.jsonl", "neuro"),
    ("Qwen3.5-4B reader + engine (base, zero-shot)", VAL, "preds/dawasaathi-reader-eval-base-v2/base_val300.jsonl", "neuro"),
    ("Qwen3.5-4B reader + engine (base, 4-shot prompt)", VAL, "preds/dawasaathi-reader-eval-base-v2/base_val300_fewshot.jsonl", "neuro"),
    ("Qwen3.5-4B reader + engine (FINE-TUNED)", VAL, "preds/dawasaathi-reader-eval-v2/finetuned_val300.jsonl", "neuro"),
    ("NOISY: Qwen3.5-4B base zero-shot", VAL, "preds/dawasaathi-reader-eval-base-v2/base_val300_noisy.jsonl", "neuro"),
    ("NOISY: Qwen3.5-4B FINE-TUNED", VAL, "preds/dawasaathi-reader-eval-v2/finetuned_val300_noisy.jsonl", "neuro"),
    ("Qwen3.5-4B reader + engine (RUN 3, docs-trained)", VAL, "preds/run3/run3_val300.jsonl", "neuro"),
    ("NOISY: Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val300_noisy.jsonl", "neuro"),
    ("PHOTO->OCR: Qwen3.5-4B base zero-shot", VAL, "preds/docs-base/base_val_photo.jsonl", "neuro"),
    ("PHOTO->OCR: Qwen3.5-4B run 2", VAL, "preds/docs-run2/finetuned_val_photo.jsonl", "neuro"),
    ("PHOTO->OCR: Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val_photo.jsonl", "neuro"),
    ("FRESH PHOTO (untouched): Qwen3.5-4B base zero-shot", VAL, "preds/docs-base/base_val_photo_b.jsonl", "neuro"),
    ("FRESH PHOTO (untouched): Qwen3.5-4B run 2", VAL, "preds/docs-run2/finetuned_val_photo_b.jsonl", "neuro"),
    ("FRESH PHOTO (untouched): Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val_photo_b.jsonl", "neuro"),
    ("PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val_photo_v5.jsonl", "neuro"),
    ("FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val_photo_b_v5.jsonl", "neuro"),
    ("PDF: Qwen3.5-4B base zero-shot", VAL, "preds/docs-base/base_val_pdf.jsonl", "neuro"),
    ("PDF: Qwen3.5-4B run 2", VAL, "preds/docs-run2/finetuned_val_pdf.jsonl", "neuro"),
    ("PDF: Qwen3.5-4B RUN 3", VAL, "preds/run3/run3_val_pdf.jsonl", "neuro"),
    ("CHALLENGE: Qwen3.5-4B RUN 3", CHALLENGE, "preds/run3/run3_challenge.jsonl", "neuro"),
    ("CHALLENGE: Gemma-4-31B end-to-end (base)", CHALLENGE, "preds/base_gemma4_31b_challenge.jsonl", "e2e"),
    ("CHALLENGE: Qwen3.5-4B base zero-shot", CHALLENGE, "preds/kaggle_base/base_challenge.jsonl", "neuro"),
    ("CHALLENGE: Qwen3.5-4B FINE-TUNED", CHALLENGE, "preds/kaggle_ft/finetuned_challenge.jsonl", "neuro"),
    *[(f"{label}Qwen3.5-4B RUN {n}", refs, f"preds/run{n}/run{n}_{name}.jsonl", "neuro")
      for n in (4, 5, 6)
      for label, refs, name in (("", VAL, "val300"), ("NOISY: ", VAL, "val300_noisy"),
                                ("PHOTO, PP-OCRv5 OCR: ", VAL, "val_photo_v5"),
                                ("FRESH PHOTO, PP-OCRv5 OCR: ", VAL, "val_photo_b_v5"),
                                ("PDF: ", VAL, "val_pdf"), ("CHALLENGE: ", CHALLENGE, "challenge"))],
]


def markdown(results: dict) -> str:
    lines = ["| System | n | Correct % [95% CI] | Asked user % | **Confidently wrong %** [95% CI] |",
             "|---|---|---|---|---|"]
    for label, s in results.items():
        c, a, w = s["correct"], s["asked"], s["wrong"]
        lines.append(f"| {label} | {s['n']} | {c['pct']} [{c['ci95'][0]}–{c['ci95'][1]}] | {a['pct']} | "
                     f"**{w['pct']}** [{w['ci95'][0]}–{w['ci95'][1]}] |")
    lines += ["", "Per style (correct / asked / wrong %):", ""]
    for label, s in results.items():
        styles = "; ".join(f"{k} (n={v['n']}): {v['correct']:.0f}/{v['asked']:.0f}/{v['wrong']:.0f}" for k, v in s["by_style"].items())
        lines.append(f"- {label}: {styles}")
    return "\n".join(lines) + "\n"


def main() -> None:
    results = {}
    for label, ref_path, pred_path, mode in SYSTEMS:
        if not Path(pred_path).exists():
            print("skip (no predictions yet):", label)
            continue
        refs = {r["id"]: r for r in map(json.loads, Path(ref_path).open(encoding="utf-8"))}
        results[label] = summarize(refs, outcomes(refs, Path(pred_path), mode))
    out = Path("results")
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out / "RESULTS.md").write_text(markdown(results), encoding="utf-8")
    print(markdown(results))


if __name__ == "__main__":
    main()
