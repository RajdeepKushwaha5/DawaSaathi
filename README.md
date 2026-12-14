# DawaSaathi · दवा साथी

**Photograph a medicine bill or prescription, or just say what you take, and DawaSaathi tells you whether the
exact same medicine is sold at a government Jan Aushadhi store, how much you would save each month, and
whether the pharmacy charged you above the legal price limit.** It works in Hindi, Hinglish and English, and
shows its answer in 12 Indian languages.

Built for the Adaption *Adaptive Intelligence Challenge*: Qwen3.5-4B fine-tuned with **Adaption
AutoScientist** on data built and audited with **Adaptive Data**.

| | Link |
|---|---|
| Demo (free Kaggle notebook: example cards, score reproduction, live app link) | [rjdpsk/dawasaathi-demo-medicine-bill-checker](https://www.kaggle.com/code/rjdpsk/dawasaathi-demo-medicine-bill-checker) |
| Model on Hugging Face | [rajdeepsingh67/dawasaathi-reader-4b](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b) · [GGUF for CPU](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b-GGUF) |
| Model on Kaggle | [rjdpsk/dawasaathi-reader-4b](https://www.kaggle.com/models/rjdpsk/dawasaathi-reader-4b) (merged weights, LoRA adapter, Q4_K_M GGUF) |
| Training data | [rajdeepsingh67/dawasaathi-reader-data](https://huggingface.co/datasets/rajdeepsingh67/dawasaathi-reader-data) |
| Model card · Dataset card | [release/MODEL_CARD.md](release/MODEL_CARD.md) · [release/DATASET_CARD.md](release/DATASET_CARD.md) |

## The problem

Indian families pay for most medicines out of pocket. The government's Jan Aushadhi stores sell the same
salt, strength and form, often for 50 to 90% less, and NPPA sets a legal ceiling price for essential
medicines. But a bill says "Telma 40", not "Telmisartan 40 mg", and few people can check either fact
themselves.

## How it works

The model only **reads**. Every price, saving and overcharge is computed by code from official data, so a
model mistake cannot invent a saving.

```
photo / PDF / text ─► OCR (RapidOCR, PP-OCRv5) ─► reader (fine-tuned Qwen3.5-4B): JSON facts only
                                                     │
          checks in code: is each medicine really on the bill? OCR look-alikes? dose codes (1-0-1)?
          "SOS" with no dose? unknown name? ──► if unsure, ASK THE USER instead of guessing
                                                     │
          rules engine: exact Jan Aushadhi match (same salt, strength, form, release), price per
          tablet, monthly saving, NPPA ceiling + GST ──► fixed answer card, in the user's language
```

The headline metric is **"confidently wrong"**: how often the system gives a wrong answer *without* asking.
Every test message ends as exactly one of: **correct**, **asked the user**, or **confidently wrong**.

## Results

Correct / asked / confidently wrong, in %. Held-out messages use brands never seen in training.
"Untuned" is the same Qwen3.5-4B with the same code checks, before fine-tuning.

| Test | Messages | Untuned | **DawaSaathi (run 5)** |
|---|---|---|---|
| Clean messages | 300 | 82.3 / 11.3 / 6.3 | **95.7 / 4.3 / 0.0** |
| Typos | 300 | 61.7 / 30.3 / 8.0 | **72.0 / 27.7 / 0.3** |
| Phone photos of bills | 173 | 59.0 / 21.4 / 19.7 ¹ | **83.8 / 14.5 / 1.7** |
| Fresh photos (new render seed) | 173 | 56.1 / 26.0 / 17.9 ¹ | **85.0 / 11.6 / 3.5** |
| PDF bills | 120 | 83.3 / 8.3 / 8.3 | **96.7 / 3.3 / 0.0** |
| Realistic prescriptions, typed | 150 | 44.0 / 28.0 / 28.0 | **79.3 / 20.7 / 0.0** |
| Realistic prescriptions, photos | 150 | 28.7 / 34.7 / 36.7 | **61.3 / 32.0 / 6.7** |
| 10 more Indian languages ² | 1,351 | 72.0 / 20.7 / 7.3 | **78.7 / 20.1 / 1.2** |
| Real handwritten prescriptions ³ | 27 | 0 / 25 / 2 (17 of 73 medicines found) | 0 / 25 / 2 (**32 of 73** found) |

¹ The untuned photo runs used the older OCR engine; DawaSaathi uses PP-OCRv5.
² Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Punjabi, Odia and Urdu, localized by
Adaptive Data and kept only if our verifier confirmed the same numbers and medicines. Most "asks" here are
spelling confirmations of transliterated brand names; accepting the suggestion gives the correct card in
173 of 272 cases ([results/lang_one_tap.json](results/lang_one_tap.json)).
³ Counted per prescription; "correct" needs every medicine and dose right. Both systems ask on 25 of 27.
The two confident answers say "not in our data" for an OCR-misread name (e.g. "Remdesinir") and miss the
other medicines; they claim no saving ([results/real_rx27.json](results/real_rx27.json)).

**Other findings**

- **Thinking is not a substitute for fine-tuning.** The untuned model with reasoning on answered only 11 of
  100 clean messages within 4,096 tokens, at about 69 s each; DawaSaathi answers 96 of 100 in about 80
  tokens ([results/reasoning_baseline.json](results/reasoning_baseline.json)).
- **Real handwriting is the hard case.** On 27 real handwritten Indian prescriptions, fine-tuning nearly
  doubles the medicines found (17 → 32 of 73), but OCR still misses most handwriting, so the app asks on 25
  of 27. We found no public set of real Indian pharmacy bills; every real Indian prescription we could find
  and read is in this test.
- **Run history.** Run 3 (documents), run 4 (+ realistic prescriptions, + Adaptive Data rephrasings) and
  run 5 (+ ten languages) are compared in [results/run4_vs_run5.txt](results/run4_vs_run5.txt). Run 4 cut
  confident errors on realistic prescriptions from 11.3% to 0%; run 5 matched run 4 and is the release.

## How Adaption was used

| Tool | What we did | What we learned |
|---|---|---|
| **Adaptive Data** | Rephrased training messages; localized them into 10 Indian languages (Localize, and Translate for Odia/Urdu) | It changed facts in about half of rephrased rows and sometimes mixed scripts, so every row passes [our verifier](dawasaathi/adaptive_verify.py) (same numbers, same medicines, right script) and labels always come from our facts |
| **AutoScientist** | Trained all five runs (Gemma-4-31B, then Qwen3.5-4B). In runs 4 and 5 it searched the hyperparameters over 3 iterations each; job IDs and configs in [results/autoscientist_runs.json](results/autoscientist_runs.json) | Run 5 (job `7554b270`) picked LoRA r16 on all linear layers, 3 epochs, lr 1e-4; eval loss 0.031 → 0.019. Its win rate is judged on each run's own data, so we chose the release by our fixed held-out tests |
| **Visualize** | Explored the training data by style and source | Dashboard screenshots and notes in [results/visualize/](results/visualize/) |

## Data

- **Jan Aushadhi product list** (PMBI, Government of India) and **NPPA ceiling prices** (NPPA compendium):
  the facts the rules engine uses.
- **Indian brand catalogue** (about 254,000 brands with composition, pack and price): `data/raw/brands.csv`.
- **Training messages** are generated from real brands in five styles (bill, prescription, Hinglish voice
  note, Hindi, typos), rendered as phone photos and PDFs, and read back with OCR, so the model learns from
  real OCR errors. Details and contamination checks are in the [dataset card](release/DATASET_CARD.md).
- **Real prescriptions** for testing: the Kaggle *Handwritten Medical Prescriptions Collection*
  (mehaksingal, MIT): 27 Indian prescriptions hand-labelled in `data/real/`.
- **Real pharmacy invoices** for testing: the Kaggle *Medical Bills Dataset* (dhruvasingh; Roboflow
  "docparse", CC BY 4.0). 66 real Indian distributor-to-chemist GST invoices, every tablet and capsule line
  hand-labelled from the images (`data/real/bills_*`): 33 development bills and 33 held-out bills labelled only
  after the last training data was built.

## Run it

```bash
python -m venv .venv && .venv/Scripts/activate        # Windows; use .venv/bin/activate elsewhere
pip install -r requirements-lock.txt
python -m pytest -q                                   # unit tests
python space/app.py                                   # demo app locally; downloads the GGUF model and llama.cpp on first run
```

Reproduce the scores from saved predictions:

```bash
python -m dawasaathi.report                           # clean, typos, photos, PDF, challenge
python -m dawasaathi.gold_eval score preds/run5/run5_val_rx2_clean.jsonl preds/run5/run5_val_rx2_photo.jsonl
python -m dawasaathi.real_eval score preds/run5/run5_real_rx.jsonl
python -m dawasaathi.lang_eval preds/run5/run5_val_lang.jsonl
python -m dawasaathi.bills_eval score preds/run5/run5_real_bills.jsonl preds/run5/run5_real_bills_holdout.jsonl
```

Predictions are produced on a free Kaggle GPU by the scripts in [kaggle/](kaggle/).

## Repository layout

| Path | Contents |
|---|---|
| `dawasaathi/` | Data generation, OCR, the checks and rules engine (`pipeline.py`, `engine.py`), answer cards in 12 languages (`card_i18n.py`), scorers |
| `space/` | The Gradio demo and its build script |
| `kaggle/` | Evaluation and release scripts that run on Kaggle |
| `data/` | Catalogues, training and test sets, real-prescription labels |
| `results/` | Scores, figures, Visualize notes |
| `release/` | Model card, dataset card, translation review |
| `tests/` | Unit tests |

## Limitations

- It is information, not medical advice. The card always says to ask a doctor or pharmacist before changing a
  medicine.
- Real handwritten prescriptions are mostly unreadable to OCR; the app asks rather than guesses.
- Card translations other than Hindi and English are machine-assisted and back-translation checked, not
  reviewed by native speakers ([review](release/CARD_TRANSLATIONS_REVIEW.md)).
- Prices on training bills are generated; brand compositions and official prices are real.

## Credits

Jan Aushadhi data: Pharmaceuticals & Medical Devices Bureau of India (PMBI). Ceiling prices: National
Pharmaceutical Pricing Authority (NPPA). Base model: Qwen3.5-4B. Training: Adaption AutoScientist and
Adaptive Data. Real prescription images: Kaggle, mehaksingal (MIT). Real invoice images: Kaggle "Medical
Bills Dataset", dhruvasingh, from Roboflow Universe "docparse" (otb-lu8tk), CC BY 4.0.

## Related work

Two open-source apps check Indian medicine bills against NPPA and Jan Aushadhi prices: Bill Lens (in-browser
OCR and a learned matcher) and Dawa Buddy (an API-hosted vision model). DawaSaathi differs in what this
challenge is about: a small open model fine-tuned with Adaption to *read* bills, measured on how often it is
confidently wrong, with every price and saving computed by code from official data, and runnable on a CPU.

## License

Code: Apache-2.0. Model weights follow the base model's Apache-2.0 license.
