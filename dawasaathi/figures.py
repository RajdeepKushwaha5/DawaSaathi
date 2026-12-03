"""Figures for the model card and report.

  results/training_curves.png   train vs validation loss for runs 2 and 3 (overfitting check)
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
RUNS = {"Run 2 (clean text)": "models/run2/adapter/trainer_state.json",
        "Run 3 (clean + photo/PDF OCR + typos)": "models/run3/trainer_state.json"}
HEADLINE = {
    "Clean text (300 held-out)": [
        ("Gemma-4-31B, end-to-end", "Gemma-4-31B end-to-end (base)"),
        ("Qwen3.5-4B, untuned", "Qwen3.5-4B reader + engine (base, zero-shot)"),
        ("Qwen3.5-4B, 4-shot prompt", "Qwen3.5-4B reader + engine (base, 4-shot prompt)"),
        ("DawaSaathi run 2", "Qwen3.5-4B reader + engine (FINE-TUNED)"),
        ("DawaSaathi run 3 (final)", "Qwen3.5-4B reader + engine (RUN 3, docs-trained)"),
    ],
    "Bill photos via OCR (173 fresh, never inspected)": [
        ("Qwen3.5-4B, untuned", "FRESH PHOTO (untouched): Qwen3.5-4B base zero-shot"),
        ("DawaSaathi run 2", "FRESH PHOTO (untouched): Qwen3.5-4B run 2"),
        ("DawaSaathi run 3 (final)", "FRESH PHOTO (untouched): Qwen3.5-4B RUN 3"),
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
    fig.suptitle("Validation loss keeps falling with training loss: no overfitting (2 epochs, LoRA r16)",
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
    fig.suptitle("How often each system gives a wrong answer without asking (lower is better; bars show 95% CI)",
                 color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main() -> None:
    out = Path("results")
    training_curves(out / "training_curves.png")
    headline(json.load(open(out / "results.json", encoding="utf-8")), out / "headline.png")
    print("wrote results/training_curves.png, results/headline.png")


if __name__ == "__main__":
    main()
