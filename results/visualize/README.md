# Visualize: what we asked, what it returned

## Run 6 (the released model), 2026-12-17

Dataset: `dawasaathi-reader-run6` (Adaption id `fb6c5b6b`), the exact 8,578-row set AutoScientist trained run 6 on.
Each answer was checked against our own count on the full data (`release_out/dataset/train/run6_train.jsonl`).

| # | Question to Visualize | What it returned | Checked against the data |
|---|---|---|---|
| 0 | How many rows does this dataset have in total? | **5,000 rows** | The set has **8,578** rows: Visualize analyses the first 5,000. Every answer below is on those 5,000 rows |
| 1 | How many medicine objects are in each completion's `items` list? | 2 / 1,652 / 1,514 / 841 / 787 / 167 / 37 rows with 0–6 items (sums to 5,000) | Full data scaled to 5,000 rows: 3 / 1,622 / 1,538 / 841 / 787 / 174 / 34. **Matches** within 2% |
| 2 | Which non-Latin script appears in each prompt? | Latin only 3,179; Devanagari 635; Odia 176; Gujarati 159; Kannada 156; Telugu 148; Gurmukhi 142; Bengali 121; Tamil 110; Malayalam 99; Urdu 75 | Full data scaled: 3,173; 635; 177; 146; 155; 136; 152; 122; 111; 114; 78. **Matches**: the 10 Indian languages Adaptive Data localized into |
| 3 | Prompts with "TAX INVOICE" vs the rest: rows and average items | 834 invoice prompts, 2.81 items; 4,166 others, 2.18 items | Full data: 16.6% invoice prompts, 2.79 vs 2.19 items. **Matches**: the real-layout invoices added in run 6 carry more lines per bill |

| Rows (Visualize sees 5,000 of 8,578) | Items per completion |
|---|---|
| ![rows](run6_0_rowcount.png) | ![items](run6_1_items.png) |
| **Scripts: the 10 localized Indian languages** | **Invoice prompts carry more medicines** |
| ![scripts](run6_2_languages.png) | ![invoices](run6_3_invoices.png) |

The same session also shows AutoScientist's record for run 6: the dashboard row (Adaptive Data and AutoScientist
both "Success", AutoScientist gain 76.6%, the win rate we report as 0.77) and the exact configuration it chose,
which matches `results/autoscientist_runs.json`.

| AutoScientist runs on the dashboard | Run 6 configuration chosen by AutoScientist |
|---|---|
| ![dashboard](run6_4_dashboard.png) | ![config](run6_6_autoscientist_config.png) |

## Run 4 data, 2026-12-03

All screenshots are from the Adaption dashboard, 2026-12-03.

| # | Dataset | Question | What Visualize returned | Verified against the data |
|---|---|---|---|---|
| 0 | dashboard | — | Adaptive Data "Gain" per run: +3.8% (run 2 data), **-40.0%** (run 4 rewrite); AutoScientist gain 82.6% (run 2), 78.9% (run 3) | Matches our verifier: the run 4 rewrite changed facts in about half the rows |
| 1 | run 4 data (6 columns) | What share of rows comes from each source? | A chart over **20 sampled rows**, sources inferred from wording (bills / prescriptions / patient notes) | Real rows, but a 20-row sample; our `source` column was not used |
| 2 | same | How many medicines per message, by style? | 3.20 (Rx), 2.00 (notes), 1.25 (bills), again on **20 sampled rows** | Full data: prescription 2.53, hinglish 2.26, bill 2.20, hindi 2.17 |
| 3 | same | Use the `source` column on all 4,804 rows | Every source **0 rows · 0.0%**, captioned "Based on all 4,804 rows" | Raw upload stores only prompt/completion, so the column did not exist; the chart still claimed success |
| 4 | tagged copy (source written into each prompt) | Count rows per `[source: …]` tag | **41 rows** with values *scan, upload, text, camera, manual* and styles *receipt, note, label, form, card* | None of these values exist in the dataset (4,804 rows; true sources: clean 1,458, adaptive:rephrase 914, typo 734, photo 658, …) |
| 5 | tagged copy | Show 5 actual rows starting with `[source: photo]`, full text | The same invented 41 rows, no message text | Fabricated |

| 6 | `medication_instruction_extraction`, fresh session (original version: 1,453 clean messages) | What share of rows has each target_language value? | No such column in the original version, so it grouped a **20-row sample** by message language: English 45%, Hinglish 30%, Hindi 25% | **Correct within sampling error.** Full data by script: English 50.7% (737), Hindi 25.7% (373), Hinglish 23.6% (343) |

**Takeaways.** Visualize is useful for a quick look at a sample of real rows (attempts 1, 2 and 6). Attempt 6, in a clean session, gave a language breakdown that matches the full data within the error expected from a 20-row sample. For counting, it sampled 20 rows, and it reported a full-dataset result built on a column it could not see (attempt 3). Asked in the same shared session with the information inside the text, it produced placeholder data that is not in the dataset (attempts 4–5).

We report this in the same way as the Adaptive Data finding: every number in our submission is computed by our own code on the full data (`python -m dawasaathi.report`), and tool outputs are checked before they are trusted.
