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

**101 real Indian pharmacy invoices never used to build the model**, from a public CC BY 4.0 dataset:

- **Held-out, 33 bills:** labelled after run 6's training data was frozen.
- **Blind, 68 bills:** a fresh random sample. The [protocol](data/real/BLIND_PROTOCOL.md) and then the labels'
  SHA-256 were committed before any model saw these bills. A person checked every label against its image
  (blind to model output): 0 corrections.

Every model gets the same OCR text and prompt; the hosted ones run through Adaption's inference API with
thinking off and temperature 0 (`preds/hosted/`, `preds/qwen397b/`).

| Medicine lines read right | Held-out (77) | Blind (125) | Both (202) |
|---|---|---|---|
| Qwen3.5-4B untuned (our base) | 16 | 12 | 28 (14%) |
| **DawaSaathi run 6 (4B, laptop CPU)** | **55** | **75** | **130 (64%)** |
| Qwen3.5-397B (~100× larger) | 53 | 80 | 133 (66%) |
| GLM-5.2 | 46 | 81 | 127 (63%) |
| DeepSeek-V4.1-Flash | 39 | 71 | 110 (54%) |
| Gemma-4-26B-A4B | 43 | 63 | 106 (52%) |
| Gemma-4-31B | 35 | 68 | 103 (51%) |
| Qwen4-35B-A3B | 35 | 48 | 83 (41%) |
| GLM-5.3-Flash | 19 | 10 | 29 (14%) |

- **Fine-tuning works on real documents:** 28 → 130 lines vs its own base. On the blind set, the comparison
  fixed in advance gives 65 lines only run 6 read right and 2 only the base did (exact McNemar p = 3×10⁻¹⁷);
  bills fully correct 15 vs 1.
- **A 4B model on a laptop CPU matches the largest models Adaption hosts.** Against Qwen3.5-397B and GLM-5.2
  no difference is significant on either set: first on the held-out set, third on the blind set.
- **Weak point:** run 6 lists more products that are not in the label (16 on the blind set vs 4 for the 397B).

**Why it matters, measured on the same real bills** (`python -m dawasaathi.impact`, on the hand
labels of all 134 real invoices). Of the 173 tablet and capsule lines our catalogue recognises, **120 (69%) have
an identical Jan Aushadhi generic** (same salts, strengths, form and release). That generic is a **median 72.5%
cheaper** than the brand's listed price, and 89% of them cost at least half less. Even against the wholesale
price the chemist paid on these invoices, it is a median 64.7% cheaper. Reading the bill right is what unlocks
that saving, which is why the reader is evaluated on real bills.

**End to end: is the final answer right, not just the reading?** The family sees a verdict (exact Jan
Aushadhi generic or none, and whether the price is above the NPPA ceiling), not JSON. For each real bill we
ran the rules engine on the labels and on the model's reading, and compared the verdicts
(`python -m dawasaathi.bills_e2e`):

| Final verdict right, lines the engine can check | Held-out (52) | Blind (83) | Both (135) |
|---|---|---|---|
| Qwen3.5-4B untuned | 21 | 37 | 58 (43%) |
| **DawaSaathi run 6** | **34** | **64** | **98 (73%)** |
| Qwen3.5-397B | 32 | 63 | 95 (70%) |
| GLM-5.2 | 40 | 67 | 107 (79%) |

The rules engine absorbs small reading slips (a gross amount read as net rarely changes the verdict), so the
models end up closer than on raw reading. **Coverage limit:** our brand catalogue recognises 135 of the 202
real tablet lines (67%). For the rest the app says it cannot check the medicine rather than guessing.

Intervals and every paired test: [`results/significance.json`](results/significance.json).

![Real invoices](results/real_bills.png)

Real Indian bills write the pack as "1*10" (one strip of ten) with the strip count in a Qty column. Our
earlier synthetic bills wrote it the other way round, and run 5 learned that. On real invoices, run 5 asked
on almost everything. Run 6 fixed the notation and added 1,500 invoices in real layouts.

**Synthetic held-out tests, written in the real notation** (correct / asked / confidently wrong, in %).
Held-out messages use brands never seen in training. "Untuned" is the same Qwen3.5-4B with the same code
checks, before fine-tuning.

| Test | Messages | Untuned | Run 5 | **Run 6** |
|---|---|---|---|---|
| Clean messages | 300 | 75.0 / 10.0 / 15.0 | 73.7 / 26.0 / 0.3 | **95.3 / 4.3 / 0.3** |
| Typos | 300 | 57.3 / 29.7 / 13.0 | 57.3 / 41.7 / 1.0 | **73.0 / 26.3 / 0.7** |
| PDF bills | 120 | 82.5 / 6.7 / 10.8 | 40.8 / 59.2 / 0.0 | **97.5 / 2.5 / 0.0** |
| Phone photos of bills | 173 | — | 50.9 / 46.8 / 2.3 | **86.7 / 9.2 / 4.0** |
| Fresh photos (new render seed) | 173 | — | 51.4 / 45.7 / 2.9 | **89.0 / 6.9 / 4.0** |
| 10 more Indian languages ¹ | 1,351 | 69.9 / 20.6 / 9.5 | 65.5 / 33.3 / 1.2 | **70.6 / 28.1 / 1.3** |
| Realistic prescriptions, typed | 150 | 44.0 / 28.0 / 28.0 | 79.3 / 20.7 / 0.0 | **80.7 / 19.3 / 0.0** |
| Realistic prescriptions, photos | 150 | 28.7 / 34.7 / 36.7 | 61.3 / 32.0 / 6.7 | **62.0 / 31.3 / 6.7** |
| Real handwritten prescriptions ² | 27 | 0 / 25 / 2 (17 of 73 found) | 0 / 25 / 2 (32 of 73) | 0 / 24 / 3 (35 of 73) |

Run 6 is more often correct than run 5 on every synthetic set (exact McNemar, p < 0.0001;
[results/significance.json](results/significance.json)). On languages it is not more often correct than the
untuned model (p = 0.59), but it is far less often confidently wrong (1.3% vs 9.5%). Prescription rows
contain no pack notation and are scored as written.

On the synthetic sets in their **original, backwards notation**, run 5 is ahead in two ways:
- On clean text, PDF and noisy text, run 5 has 0–0.3% confident errors and run 6 has 2.7–9.2%.
- On languages, run 5 is correct 78.7% of the time and run 6 69.1%.

Both versions are in [results/real_notation.json](results/real_notation.json). We release run 6 because it
reads bills the way real pharmacies print them.

¹ Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Punjabi, Odia and Urdu, localized by
Adaptive Data and kept only if our verifier confirmed the same numbers and medicines. Most "asks" here are
spelling confirmations of transliterated brand names.
² Counted per prescription; "correct" needs every medicine and dose right. OCR misses most handwriting, so
the app asks rather than guesses ([results/real_rx27.json](results/real_rx27.json)).

**Other findings**

- **Fine-tuning beat prompting and thinking.**
  - Four worked examples in the prompt made the untuned model worse (72.3% vs 82.3% correct on clean text).
  - With reasoning on, it answered only 11 of 100 clean messages within 4,096 tokens, at about 69 s each
    ([results/reasoning_baseline.json](results/reasoning_baseline.json)).
- **Quantisation is free.** The 2.6 GB Q4_K_M GGUF gave the same outcome as the full model on 118 of 120
  messages, at about 40 s per bill on a 4-core CPU.
- **Training curves.** Validation loss falls from 0.025 to 0.013 by step 96, then rises slightly to 0.014 in
  the last epoch ([results/training_curves.png](results/training_curves.png)).

## How Adaption was used

| Tool | What we did | What we learned |
|---|---|---|
| **Adaptive Data** | Rephrased training messages; localized them into 10 Indian languages (Localize, and Translate for Odia/Urdu) | It changed facts in about half of rephrased rows and sometimes mixed scripts, so every row passes [our verifier](dawasaathi/adaptive_verify.py) (same numbers, same medicines, right script) and labels always come from our facts |
| **AutoScientist** | Trained all six runs (Gemma-4-31B, then Qwen3.5-4B). In runs 4–6 it searched the hyperparameters over 3 iterations each; job IDs and configs in [results/autoscientist_runs.json](results/autoscientist_runs.json) | Run 6 (job `2c58e1c1`) picked LoRA r32/α64 on all linear layers, 4 epochs, lr 1.5e-4. Its win rate is an AI judge on each run's own data and varies between runs, so we chose the release by our fixed held-out tests |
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
python -m dawasaathi.notation_eval score              # synthetic sets in real notation, base/run 5/run 6
python -m dawasaathi.bills_eval score preds/run6/run6_real_bills.jsonl preds/run6/run6_real_bills_holdout.jsonl
python -m dawasaathi.stats                            # confidence intervals and paired tests
python -m dawasaathi.gold_eval score preds/run6/run6_val_rx2_clean.jsonl preds/run6/run6_val_rx2_photo.jsonl
python -m dawasaathi.real_eval score preds/run6/run6_real_rx.jsonl
python -m dawasaathi.figures                          # figures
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
- Both real-invoice test sets come from one public dataset of distributor invoices from one region, and some
  distributors appear in both; retail chemist receipts are untested.
- 4.0% of synthetic bill photos are confidently wrong (OCR drops or merges lines).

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
