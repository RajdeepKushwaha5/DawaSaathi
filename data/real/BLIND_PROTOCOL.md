# Blind real-invoice test: protocol (written before labelling finished and before any model was run)

Written 2026-12-17, committed before any model saw these bills. Everything below is fixed in advance;
the results are reported whatever they are.

## Bills

- Source: Kaggle "Medical Bills Dataset" (dhruvasingh), exported from Roboflow "docparse", CC BY 4.0.
- Our earlier tests used the dataset's `test` split (dev, 33 bills) and `valid` split (held-out, 33 bills).
  This test uses the **`train` split**, which no earlier test, prompt or training row was built from.
  Roboflow stores each source bill as 3 randomly rotated copies; we take one copy per source bill and turn
  it upright.
- Sample: the 275 unique source bills sorted by name, shuffled with `random.Random(20261217)`; the first 95.
- Included: every sampled bill with at least one tablet or capsule line (the same rule as the earlier tests).
  Other lines (injections, creams, syrups and the like) are "optional": reading them is allowed, not required.
- Labels are written from the bill images by the same rules as `bills_eval.py` (brand, strips, pack size, the
  line amounts printed on the bill). A person then checks every label against its image. The label file's
  SHA-256 is committed before any prediction is made.

## Systems (all run once, greedy decoding, no retries, no prompt changes)

- Qwen3.5-4B untuned (base), and DawaSaathi run 6 (released model), bf16 on a Kaggle GPU.
- Qwen3.5-397B and the other models Adaption hosts, through Adaption's API, thinking off, temperature 0.
- All see the same input: PP-OCRv5 text of the upright image plus the same instruction.

## Scoring (unchanged code: `python -m dawasaathi.bills_eval score`)

- Per bill: correct / asked / confidently wrong. Per line: right or not.
- Primary comparison, fixed now: run 6 vs base on lines right (exact McNemar, paired by line) and the
  confidently-wrong rate. Secondary: run 6 vs Qwen3.5-397B. Intervals: Wilson for proportions,
  per-bill cluster bootstrap for lines.
- Nothing about the model or the scoring changes after this commit.
