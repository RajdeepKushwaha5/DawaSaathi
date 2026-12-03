---
license: cc-by-sa-4.0
language:
  - hi
  - en
task_categories:
  - text-generation
  - token-classification
tags:
  - healthcare
  - india
  - hindi
  - hinglish
  - ocr
  - information-extraction
  - jan-aushadhi
  - adaption
pretty_name: DawaSaathi reader data (Indian medicine bills → JSON facts)
size_categories:
  - 1K<n<10K
configs:
  - config_name: default
    data_files:
      - split: train
        path: train/run3_train.jsonl
      - split: validation
        path: eval/val300_reference.jsonl
---

# DawaSaathi reader data

Training and evaluation data for [dawasaathi-reader-4b](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b).
The model reads a messy Indian medicine bill, prescription or voice note and returns only the facts printed
in it as JSON. A rules engine then computes the Jan Aushadhi generic, the saving and any NPPA overcharge.

> Credit: product and price data come from **PMBI (Jan Aushadhi)** and the **National Pharmaceutical Pricing
> Authority (NPPA), Government of India**. See `catalogue/SOURCES.md`.

## What one example looks like

Input (an OCR reading of a phone photo of a bill: spaces lost, `O` read as `0`):

```
Pharmacybill:
Dolvex201x10Rs.380.00
Cachof0200mg/500mg10x1Rs.22.50
```

Target (only what is printed; `null` for anything not stated; the model never calculates):

```json
{"items": [{"brand": "Dolvex 20", "pack_size": 1, "strips": 10, "units": null, "amount": 380.0, "doses_per_day": null},
           {"brand": "Cachof 0 200 mg/500 mg", "pack_size": 10, "strips": 1, "units": null, "amount": 22.5, "doses_per_day": null}]}
```

## Files

| Path | Rows | What it is |
|---|---|---|
| `train/run3_train.jsonl` | 3,000 | **Final training set** (run 3). `source` says how each row was made, see below |
| `train/run2_train.jsonl` | 3,000 | The same 3,000 messages as clean text (run 2) |
| `eval/val300_reference.jsonl` | 300 | Held-out messages with the full reference answer card and per-medicine verdicts |
| `eval/challenge.jsonl` | 10 | Hand-written real-world cases (real brands, GST bills, Rx shorthand, Devanagari voice) |
| `eval/inputs/*.jsonl` | | The exact reader prompts used for every reported number: `val300`, `val300_noisy`, `val_photo`, `val_photo_b`, `val_pdf`, `val300_fewshot`, `challenge` |
| `eval/photos/*.jpg` | | Sample rendered photos of held-out bills |
| `catalogue/` | | The public source files: PMBI product list, NPPA ceiling prices, brand → composition list |

## How the training data was made

1. **Messages.** Each message is generated from the real catalogue: a real brand (from `brands.csv`) with its
   real pack size and a plausible price, in one of five styles: pharmacy bill (table, memo, strip, plain
   layouts, GST lines), prescription (OD/BD/TDS, 1-0-1 codes), Hinglish voice note (spoken numbers such as
   "chalis"), Hindi voice note in Devanagari (brand names transliterated 60% of the time), and a small number
   of messages with no medicine at all. The target is the exact set of facts printed. Bills never state a
   dose, so `doses_per_day` is `null`; prescriptions never state a price.
2. **Real document noise (run 3).** Each of the 3,000 messages is used **once**, as one of:

   | `source` | Rows | How |
   |---|---|---|
   | `clean` | 1,458 | unchanged |
   | `photo` | 548 | rendered as a phone photo (11 printed fonts, 4 handwriting fonts for prescriptions; skew, blur, low light, faded thermal paper, low resolution, JPEG) and read back with RapidOCR |
   | `pdf` | 129 | rendered as a digital invoice PDF and read back from its text layer |
   | `typo` | 734 | OCR and keyboard typos: 0/O, 1/l, rn/m, dropped or doubled letters, glued strengths |
   | `photo->typo`, `pdf->typo` | 131 | a photo whose OCR destroyed a fact, replaced by its typo version |

   **Label safety:** a photo or PDF row is kept only if every number in the target (pack, strips, units,
   amount) is still printed in the OCR text and the brand is still recognisable. Otherwise the model would be
   taught to invent a number it cannot see, which is exactly the "confidently wrong" failure the project
   measures.
3. **Split by brand.** Validation, challenge and test messages use brands that never occur in training
   (one exception, `Azithral 500` in the challenge set, is disclosed below).

## Adaption Adaptive Data: what we found

Run 2's data was passed through Adaption **Adaptive Data** (deduplication, a brand-safety Blueprint). The
original prompt/completion pairs came back 3,000/3,000 identical, which confirms the data is clean. The
**enhanced** completions changed a fact in 866 of 3,000 rows (29%): the strip count in 599, the brand in 275,
the units in 126, the pack size in 118, the dose in 28. For an extraction task, a changed fact is a wrong label,
so the models were trained on the original columns. We report this because it is useful to other teams doing
extraction work.

## Contamination check

`dawasaathi/contamination.py` compares every evaluation message with every training message:

| Eval set | Exact duplicates | Shares a 13-token run | Real brands shared with train |
|---|---|---|---|
| val300 | 3 (one-line messages naming made-up "unknown" brands, e.g. "Nerapil 500 दिन में 1 बार") | 0 | 0 |
| challenge | 0 | 0 | 1 (`Azithral 500`) |

## Intended use and limits

For training and evaluating readers of Indian pharmacy documents. The messages are synthetic: the brands,
compositions and official prices are real, but the purchases and prices on the bills are generated.
Handwriting is simulated with handwriting fonts, not real handwriting. Prices change: NPPA ceilings are
revised every April.

## Licence

CC BY-SA 4.0 (the brand list is CC BY-SA 4.0). PMBI and NPPA data are public Government of India data and must
be credited as above.
