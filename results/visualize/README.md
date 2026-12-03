# Visualize: what we asked, what it returned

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
