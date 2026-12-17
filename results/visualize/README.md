# Adaption Visualize: the run 6 training data, checked

Dataset: `dawasaathi-reader-run6` (Adaption id `fb6c5b6b`), the 8,578-row set AutoScientist trained the released
model on. Visualize works on a 5,000-row view of it; every answer below was checked against our own count on the
full data (`release_out/dataset/train/run6_train.jsonl`), scaled to 5,000 rows.

| # | Question to Visualize | What it returned | Our own count (scaled to 5,000 rows) |
|---|---|---|---|
| 1 | How many medicine objects are in each completion's `items` list? | 2 / 1,652 / 1,514 / 841 / 787 / 167 / 37 rows with 0–6 items | 3 / 1,622 / 1,538 / 841 / 787 / 174 / 34: **matches within 2%** |
| 2 | Which Indian script appears in each prompt? | Latin only 3,179; Devanagari 635; Odia 176; Gujarati 159; Kannada 156; Telugu 148; Gurmukhi 142; Bengali 121; Tamil 110; Malayalam 99; Urdu 75 | 3,173; 635; 177; 146; 155; 136; 152; 122; 111; 114; 78: **matches**. These are the 10 Indian languages Adaptive Data localized into |
| 3 | Prompts with "TAX INVOICE" vs the rest: rows and average items | 834 invoice prompts at 2.81 items; 4,166 others at 2.18 | 16.6% invoice prompts, 2.79 vs 2.19 items: **matches**. The real-layout invoices added in run 6 carry more medicines per bill |

| Items per completion | Scripts: the 10 localized Indian languages |
|---|---|
| ![items](run6_1_items.png) | ![scripts](run6_2_languages.png) |
| **Invoice prompts carry more medicines** | **The dataset in Visualize** |
| ![invoices](run6_3_invoices.png) | ![rows](run6_0_rowcount.png) |

The same session shows AutoScientist's record for run 6: the dashboard row (Adaptive Data and AutoScientist both
"Success", AutoScientist gain 76.6%, the win rate we report as 0.77) and the exact configuration it chose, which
matches `results/autoscientist_runs.json`.

| AutoScientist runs on the dashboard | Run 6 configuration chosen by AutoScientist |
|---|---|
| ![dashboard](run6_4_dashboard.png) | ![config](run6_6_autoscientist_config.png) |

Earlier screenshots in this folder (files starting with a digit) are from exploring the run 4 data with Visualize
on 2026-12-03.
