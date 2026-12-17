---
license: cc-by-sa-4.0
language:
  - hi
  - en
  - bn
  - mr
  - te
  - ta
  - gu
  - kn
  - ml
  - pa
  - or
  - ur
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
        path: train/run6_train.jsonl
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
| `train/run6_train.jsonl` | 8,578 | Run 6: run 5's rows with the real pack notation, plus 1,500 invoices in real Indian GST layouts (see step 7) |
| `train/run5_train.jsonl` | 7,078 | Run 5. `source` says how each row was made, see below |
| `train/run3_train.jsonl` | 3,000 | Run 3: clean, photo-OCR, PDF and typo versions of 3,000 messages |
| `train/run2_train.jsonl` | 3,000 | The same 3,000 messages as clean text (run 2) |
| `eval/val300_reference.jsonl` | 300 | Held-out messages with the full reference answer card and per-medicine verdicts |
| `eval/val_rx2.jsonl` | 150 | Held-out realistic prescriptions with gold cards (typed and photo versions) |
| `eval/challenge.jsonl` | 10 | Hand-written real-world cases (real brands, GST bills, Rx shorthand, Devanagari voice) |
| `eval/real_prescriptions.jsonl` | 27 | Labels for 27 real handwritten Indian prescriptions: medicines and doses only. The photos are in the Kaggle *Handwritten Medical Prescriptions Collection* (mehaksingal, MIT; `kaggle_image` gives the file). Their OCR text is not republished because it contains patient names |
| `eval/real_bills_dev.jsonl` | 33 | Real Indian pharmacy invoices (development set): every tablet/capsule line with quantity, pack and the printed line amounts, labelled from the images; plus the OCR text |
| `eval/real_bills_holdout.jsonl` | 33 | Real Indian pharmacy invoices (held-out set), labelled after run 6's data was built; never used to design anything |
| `eval/inputs/*.jsonl` | | The exact reader prompts used for every reported number, including `val_lang` (1,351 held-out messages in 10 languages) |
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
3. **Realistic prescriptions (run 4).** 800 prescriptions in the layout Indian clinics use: clinic header,
   doctor and registration number, vitals, complaints, `Tab`/`Cap` prefixes, `1-0-1` and `1—0—1` codes,
   doses written on the next line, `SOS`, durations. Rows: `rx2:photo` 396, `rx2:clean` 258, `rx2:typo` 119,
   `rx2:photo->typo` 27.
4. **Adaptive Data rephrasings (run 4).** 1,004 clean messages rephrased by Adaption Adaptive Data
   (`adaptive:rephrase` 914, `adaptive:localize-hi` 90), each kept only if our verifier passed (below).
5. **Ten Indian languages (run 5).** 2,274 training messages localized by Adaptive Data into Bengali (210),
   Marathi (230), Telugu (234), Tamil (190), Gujarati (251), Kannada (266), Malayalam (195), Punjabi (260),
   Odia (304) and Urdu (134), using Localize (India) and, for Odia and Urdu, Translate. Each language has two
   variants: `latin` keeps brand names in English letters, `native` writes them in the local script, as people
   do. Labels are always our original facts.
6. **Split by brand.** Validation, challenge and test messages use brands that never occur in training.
7. **Real invoice layouts (run 6).** Testing run 5 on 33 real pharmacy invoices showed a mistake in our own
   generator: synthetic bills wrote the pack as `{pack}x{strips}` ("10x1"), but Indian bills write `1*10`
   (one strip of ten) and put the strips bought in a separate Qty column. Run 6 (`dawasaathi/invoice_data.py`,
   `run6_data.py`) rewrites the 539 affected rows to the real notation (labels unchanged) and adds 1,500
   invoices in five column orders copied from real bills (Qty, Free, Pack, MRP, Rate, Amount, Discount,
   Taxable, GST, Net), with real brands, MRPs and pack sizes from the training split: 453 phone-photo OCR
   reads, 385 clean, 231 typo, 212 PDF, and 219 photos whose OCR lost a number and were replaced by their typo
   version. Those 33 invoices therefore became a development set; a second set of 33, from the source
   dataset's validation split, was labelled only after run 6's data was built and is the held-out test.

Why not every row went through Adaptive Data: for an extraction task a changed fact is a wrong label, and our
audit (below) found Adaptive Data changed facts in about half of rephrased rows. So Adaptive Data is used where
it adds what we cannot generate ourselves (natural rephrasings, ten languages), every such row passes our fact
verifier, and rows whose exact numbers matter (bills, OCR reads) are uploaded as passthrough.
   The ten-language test is built the same way from the 300 held-out validation messages.

Final mix (`data/run5/sources.json`): 3,000 run-3 rows + 800 prescriptions + 1,004 rephrasings + 2,274
language rows = **7,078**.

**Seen in Adaption Visualize** (run 6 data, 8,578 rows; Visualize analyses the first 5,000). Both charts match our own counts on the full data within 2%: 36.5% of prompts contain one of the ten Indian scripts, and prompts laid out as GST tax invoices carry 2.8 medicines on average against 2.2 for the rest. Full checks: [`results/visualize/`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/results/visualize/README.md).

| Scripts in the prompts | Medicines per answer |
|---|---|
| ![Scripts](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_2_languages.png) | ![Items](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_1_items.png) |

## Adaption Adaptive Data: what we found, and the verifier

Adaptive Data is fast at producing natural variety, but for an extraction task a changed fact is a wrong
label. Our audit:

- On run 2's data, the original pairs came back 3,000/3,000 identical, but the **enhanced** completions changed
  a fact in 866 of 3,000 rows (29%): the strip count in 599, the brand in 275, the units in 126, the pack size
  in 118, the dose in 28.
- Rephrasing changed a number or dropped a brand in about half of rows, sometimes wrapped the message in a
  request ("Please rephrase…"), and sometimes mixed scripts in Hindi.
- Localization sometimes returned the wrong language, respelled brand names (e.g. "Falcized" → "Falsized"),
  or changed digits.

So every Adaptive Data row passes `dawasaathi/adaptive_verify.py` before training: the same numbers as the
original (native digits and number words normalised), every brand still present (in English letters or
transliterated), only the target language's script, and not an unchanged copy. Labels come from our facts,
never from Adaptive Data's completions. 14 rows in run 4 that a later, stricter version of the verifier
rejects are disclosed in the repo (`data/adapt4/verified_strict.jsonl`).

## Contamination check

`dawasaathi/contamination.py` compares every evaluation message with every run-5 training message:

| Eval set | Exact duplicates | Shares a 13-token run | Real brands shared with train |
|---|---|---|---|
| val300 | 0 | 0 | 0 |
| challenge | 0 | 0 | 0 |
| val_rx2 (realistic prescriptions) | 0 | 4 (clinic-header boilerplate) | 0 |

The 27 real prescriptions come from a public Kaggle collection and were never used for training.
Disclosure: their layouts informed the realistic-prescription generator (clinic headers, `Tab` prefixes, next-line doses).

## Intended use and limits

For training and evaluating readers of Indian pharmacy documents. The messages are synthetic: the brands,
compositions and official prices are real, but the purchases and prices on the bills are generated. We found
only one public set of real Indian pharmacy bills (the Roboflow "docparse" invoices on Kaggle, used here for
testing only). Handwriting is simulated with handwriting fonts; on real
handwriting, OCR is the bottleneck. The ten-language rows are machine-localized and machine-verified for
facts, not reviewed by native speakers. Prices change: NPPA ceilings are revised every April.

## Licence

CC BY-SA 4.0 (the brand list is CC BY-SA 4.0). PMBI and NPPA data are public Government of India data and must
be credited as above.

Real invoice images: "Medical Bills Dataset" by dhruvasingh on Kaggle
(kaggle.com/datasets/dhruvasingh/medical-bills-dataset), exported from the Roboflow project "docparse"
(universe.roboflow.com/otb-lu8tk/docparse-ewrjc), CC BY 4.0. We release our labels and OCR text for them.
Real prescription images: Kaggle "Handwritten Medical Prescriptions Collection" (mehaksingal, MIT); we release
labels only.
