"""Confidence intervals and paired significance tests for the results tables.

The AutoScientist win rate is a model-judged score that moves a few points between identical runs, so the
release claims rest on our own exact scoring instead, reported with uncertainty:

- Wilson 95% intervals for "share of bills fully correct".
- Exact McNemar (two-sided sign test on discordant pairs) for run 6 vs another model on the same items.
- Bill-level (cluster) bootstrap 95% intervals for "share of medicine lines read right", since lines on one
  bill are not independent.

Usage: python -m dawasaathi.stats      # writes results/significance.json
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Hashable, Mapping, Sequence

Z95 = 1.959964
BOOTSTRAP_DRAWS = 10_000


def wilson_ci(successes: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(a: Mapping[Hashable, bool], b: Mapping[Hashable, bool]) -> dict:
    """Two-sided exact test that a and b are equally often right on the items both were scored on."""
    shared = a.keys() & b.keys()
    a_only = sum(a[k] and not b[k] for k in shared)
    b_only = sum(b[k] and not a[k] for k in shared)
    n = a_only + b_only
    tail = sum(math.comb(n, i) for i in range(min(a_only, b_only) + 1)) / 2 ** n if n else 1.0
    return {"n": len(shared), "a_only": a_only, "b_only": b_only, "p": min(1.0, 2 * tail)}


def cluster_bootstrap_ci(clusters: Sequence[tuple[int, int]], seed: int = 0,
                         draws: int = BOOTSTRAP_DRAWS) -> tuple[float, float]:
    """95% interval for sum(right)/sum(total), resampling whole clusters (bills)."""
    rng = random.Random(seed)
    rates = []
    for _ in range(draws):
        sample = [clusters[rng.randrange(len(clusters))] for _ in clusters]
        total = sum(t for _, t in sample)
        rates.append(sum(r for r, _ in sample) / total if total else 0.0)
    rates.sort()
    return (rates[int(0.025 * draws)], rates[int(0.975 * draws) - 1])


def _bill_preds(model: str, split: str) -> Path:
    """Our own models live in preds/<model>/; models hosted by Adaption in preds/hosted/."""
    suffix = "" if split == "dev" else f"_{split}"
    own = Path(f"preds/{model}/{model}_real_bills{suffix}.jsonl")
    return own if own.exists() else Path(f"preds/hosted/{model}_real_bills{suffix}.jsonl")


def _bills(models: Sequence[str], split: str) -> dict:
    from .bills_eval import score
    rows = {m: {r["id"]: r for r in score(_bill_preds(m, split))["rows"]} for m in models}
    out: dict = {}
    for m, by_id in rows.items():
        correct = sum(r["outcome"] == "correct" for r in by_id.values())
        clusters = [(r["line_ok"], r["required"]) for r in by_id.values()]
        lines_right, lines = sum(c[0] for c in clusters), sum(c[1] for c in clusters)
        out[m] = {"bills_correct": [correct, len(by_id)], "bills_correct_ci95": wilson_ci(correct, len(by_id)),
                  "lines_right": [lines_right, lines], "lines_right_ci95": cluster_bootstrap_ci(clusters)}
    for other in models[:-1]:
        right = {m: {k: r["outcome"] == "correct" for k, r in rows[m].items()} for m in (other, models[-1])}
        out[f"{models[-1]}_vs_{other}_bills"] = mcnemar_exact(right[models[-1]], right[other])
        lines = {m: {f"{k}#{i}": ok for k, r in rows[m].items() for i, ok in enumerate(r["lines"])}
                 for m in (other, models[-1])}
        out[f"{models[-1]}_vs_{other}_lines"] = mcnemar_exact(lines[models[-1]], lines[other])
    return out


def _end_to_end(models: Sequence[str], split: str) -> dict:
    """Final verdict (Jan Aushadhi status, generic, NPPA flag) from the model's reading vs from the labels."""
    from .bills_e2e import score
    out: dict = {}
    for m in models:
        result = score(_bill_preds(m, split))
        clusters = [(r["right"], r["checkable"]) for r in result["rows"] if r["checkable"]]
        out[m] = {**result["summary"], "lines_answered_right_ci95": cluster_bootstrap_ci(clusters)}
    return out


def _synthetic(models: Sequence[str]) -> dict:
    from . import lang_eval
    from .notation_eval import FULL_PREDS, INPUTS, SETS, VAL, _sources
    from .report import outcomes
    refs = {r["id"]: r for r in map(json.loads, VAL.open(encoding="utf-8"))}
    out: dict = {}
    for name in SETS:
        right = {}
        for m in models:
            merged = Path(f"preds/{m}/{m}_{name}_rnmerged.jsonl")
            if not merged.exists():
                continue
            if name == "val_lang":
                src = _sources(INPUTS / "val_lang_inputs.jsonl", INPUTS / "val_lang_rn_inputs.jsonl")
                outs = lang_eval.score(merged, refs, src)
            else:
                outs = outcomes(refs, merged, "neuro")
            right[m] = {k: v == "correct" for k, v in outs.items()}
        last = models[-1]
        if last not in right:
            continue
        for m, r in right.items():
            out.setdefault(name, {})[m] = {"correct": [sum(r.values()), len(r)],
                                           "correct_ci95": wilson_ci(sum(r.values()), len(r))}
        for other in [m for m in right if m != last]:
            out[name][f"{last}_vs_{other}"] = mcnemar_exact(right[last], right[other])
    return out


def main(out: Path = Path("results/significance.json")) -> None:
    models = ("base", "run5", "run6")                 # the last one is compared with each of the others
    hosted = ("gemma-4-26b-a4b-it", "gemma-4-31b-it", "glm-5.3-flash", "glm-5.2", "deepseek-v4.1-flash-1017",
              "qwen4-35b-a3b", "qwen397b")             # every model Adaption hosts that answered; same prompt, thinking off
    bill_models = ("base", "run5", *hosted, "run6")
    table = {"real_bills_holdout": _bills(bill_models, "holdout"), "real_bills_dev": _bills(bill_models, "dev"),
             "real_notation": _synthetic(models)}
    blind = [m for m in ("base", *hosted, "run6") if _bill_preds(m, "blind").exists()]
    if Path("data/real/bills_blind_labels.jsonl").exists() and blind and blind[-1] == "run6":
        table["real_bills_blind"] = _bills(blind, "blind")
        table["end_to_end"] = {split: _end_to_end(("base", *hosted, "run6"), split) for split in ("holdout", "blind")}
    out.write_text(json.dumps(table, indent=1), encoding="utf-8")
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
