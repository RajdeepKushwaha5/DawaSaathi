"""Figures for the model card and report.

  results/training_curves.png   train vs validation loss for runs 5 and 6 (overfitting check)
  results/real_bills.png        held-out real invoices: lines read right and bills fully correct, with 95% CIs
  results/headline.png          "confidently wrong" rate with 95% CIs, per system, on clean text and fresh photos

Usage: python -m dawasaathi.figures   (after python -m dawasaathi.report)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TRAIN, EVAL = "#257de0", "#f47230"          # categorical slots 1-2 (validated pair)
BAR = "#257de0"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
RUNS = {"Run 5 (prescriptions, rephrasings, 10 languages)": "results/run5/trainer_state.json",
        "Run 6, final (+ real invoice layouts and notation)": "results/run6/trainer_state.json"}
REAL_BILLS = (("DawaSaathi run 6 (4B, this model)", "run6"), ("Qwen3.5-397B (~100x larger)", "qwen397b"),
              ("GLM-5.2", "glm-5.2"), ("DeepSeek-V4.1-Flash", "deepseek-v4.1-flash-1017"),
              ("Gemma-4-31B", "gemma-4-31b-it"), ("Gemma-4-26B-A4B", "gemma-4-26b-a4b-it"),
              ("Qwen4-35B-A3B", "qwen4-35b-a3b"), ("GLM-5.3-Flash", "glm-5.3-flash"),
              ("Qwen3.5-4B, untuned (our base)", "base"))
OURS, OTHERS = "#257de0", "#b9b9b9"          # our model in the series blue; every other model recessive grey
HEADLINE = {
    "Clean text (300 held-out)": [
        ("Gemma-4-31B, end-to-end", "Gemma-4-31B end-to-end (base)"),
        ("Qwen3.5-4B, untuned", "Qwen3.5-4B reader + engine (base, zero-shot)"),
        ("Qwen3.5-4B, 4-shot prompt", "Qwen3.5-4B reader + engine (base, 4-shot prompt)"),
        ("DawaSaathi run 3", "Qwen3.5-4B reader + engine (RUN 3, docs-trained)"),
        ("DawaSaathi run 5 (final)", "Qwen3.5-4B RUN 5"),
    ],
    "Bill photos via OCR (173 fresh renders)": [
        ("Qwen3.5-4B, untuned *", "FRESH PHOTO (untouched): Qwen3.5-4B base zero-shot"),
        ("DawaSaathi run 3", "FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3"),
        ("DawaSaathi run 5 (final)", "FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 5"),
    ],
}


def style(ax) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def training_curves(out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    for ax, (title, path) in zip(axes, RUNS.items()):
        log = json.load(open(path))["log_history"]
        train = [(x["step"], x["loss"]) for x in log if "loss" in x]
        valid = [(x["step"], x["eval_loss"]) for x in log if "eval_loss" in x]
        ax.plot(*zip(*train), color=TRAIN, linewidth=2, label="training loss")
        ax.plot(*zip(*valid), color=EVAL, linewidth=2, marker="o", markersize=6, label="validation loss")
        ax.annotate(f"{valid[-1][1]:.3f}", valid[-1], textcoords="offset points", xytext=(6, 4), color=INK, fontsize=9)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        ax.set_xlabel("training step", color=MUTED, fontsize=9)
        style(ax)
    axes[0].set_ylabel("loss", color=MUTED, fontsize=9)
    axes[0].legend(frameon=False, fontsize=9, labelcolor=INK)
    fig.suptitle("Validation loss falls with training loss; in run 6 it flattens after step 96 and ticks up slightly in the last epoch",
                 color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def headline(results: dict, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [5, 3]}, sharey=True)
    for ax, (title, systems) in zip(axes, HEADLINE.items()):
        names = [n for n, _ in systems]
        rows = [results[key]["wrong"] for _, key in systems]
        values = [r["pct"] for r in rows]
        errors = [[v - r["ci95"][0] for v, r in zip(values, rows)], [r["ci95"][1] - v for v, r in zip(values, rows)]]
        ax.bar(range(len(names)), values, color=BAR, width=0.6, yerr=errors, ecolor=MUTED, capsize=3)
        for i, (v, r) in enumerate(zip(values, rows)):     # label sits above the CI whisker, never on it
            ax.annotate(f"{v:.1f}%", (i, r["ci95"][1]), textcoords="offset points", xytext=(0, 4),
                        ha="center", fontsize=9, color=INK)
        ax.set_xticks(range(len(names)), names, rotation=20, ha="right", fontsize=8.5, color=INK)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        style(ax)
    axes[0].set_ylabel("confidently wrong answers (%)", color=MUTED, fontsize=9)
    fig.suptitle("How often each system gives a wrong answer without asking (lower is better; bars show 95% CI; * older OCR)",
                 color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def real_bills(significance: dict, out: Path) -> None:
    """Medicine lines read right on real invoices never used to build the model: the 33-bill held-out set and
    the 68-bill blind set (labels frozen before any model ran). Every model sees the same OCR text and prompt."""
    sets = [("Held-out: 33 real invoices, 77 lines", significance["real_bills_holdout"])]
    if "real_bills_blind" in significance:
        sets.append(("Blind, frozen before any model ran: 68 invoices, 125 lines", significance["real_bills_blind"]))
    order = [(n, m) for n, m in REAL_BILLS if all(m in s for _, s in sets)]
    fig, axes = plt.subplots(1, len(sets), figsize=(6.2 * len(sets), 0.42 * len(order) + 1.6), sharey=True)
    axes = axes if len(sets) > 1 else [axes]
    for ax, (title, table) in zip(axes, sets):
        for row, (_, m) in enumerate(order):
            right, total = table[m]["lines_right"]
            low, high = (100 * x for x in table[m]["lines_right_ci95"])
            value = 100 * right / total
            ax.barh(row, value, color=OURS if m == "run6" else OTHERS, height=0.62)
            ax.errorbar(value, row, xerr=[[value - low], [high - value]], color=MUTED, capsize=2.5, linewidth=1)
            ax.annotate(f"{right}/{total}", (high, row), textcoords="offset points", xytext=(5, -3),
                        fontsize=8.5, color=INK)
        ax.set_yticks(range(len(order)), [n for n, _ in order], fontsize=8.5, color=INK)
        ax.set_ylim(len(order) - 0.5, -0.5)   # first row on top (shared y axis: set limits, do not invert twice)
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of medicine lines read right (95% CI)", color=MUTED, fontsize=9)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        style(ax)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
    fig.suptitle("Real Indian pharmacy invoices: the 4B DawaSaathi reader vs every model Adaption hosts",
                 color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main() -> None:
    out = Path("results")
    training_curves(out / "training_curves.png")
    headline(json.load(open(out / "results.json", encoding="utf-8")), out / "headline.png")
    real_bills(json.load(open(out / "significance.json", encoding="utf-8")), out / "real_bills.png")
    print("wrote results/training_curves.png, results/headline.png, results/real_bills.png")


if __name__ == "__main__":
    main()
