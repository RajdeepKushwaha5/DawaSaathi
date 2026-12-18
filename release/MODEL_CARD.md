---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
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
pipeline_tag: image-text-to-text
library_name: transformers
tags:
  - healthcare
  - india
  - hindi
  - hinglish
  - information-extraction
  - ocr
  - invoices
  - jan-aushadhi
  - lora
  - adaption
  - autoscientist
datasets:
  - rajdeepsingh67/dawasaathi-reader-data
  - rajdeepsingh67/indian-pharmacy-invoices
model-index:
  - name: DawaSaathi Reader 4B
    results:
      - task:
          type: image-text-to-text
          name: Reading medicine lines from real Indian pharmacy invoices
        dataset:
          type: rajdeepsingh67/indian-pharmacy-invoices
          name: Real Indian Pharmacy Invoices (held-out, 33 bills)
          split: holdout
        metrics:
          - type: accuracy
            name: Medicine lines read right (%)
            value: 71.4
      - task:
          type: image-text-to-text
          name: Reading medicine lines from real Indian pharmacy invoices
        dataset:
          type: rajdeepsingh67/indian-pharmacy-invoices
          name: Real Indian Pharmacy Invoices (blind, 68 bills, pre-registered)
          split: blind
        metrics:
          - type: accuracy
            name: Medicine lines read right (%)
            value: 60.0
---

# DawaSaathi Reader 4B · दवा साथी

**Reads Indian medicine bills, pharmacy invoices, prescriptions and voice notes (typed, phone photos or PDFs)
and returns only the facts printed on them as JSON.** It is the "reader" half of
[DawaSaathi](https://www.kaggle.com/code/rjdpsk/dawasaathi-demo-medicine-bill-checker), a Hindi assistant that tells a
family whether the exact same medicine is sold at a government **Jan Aushadhi** store, how much they would
save each month, and whether they were charged above the **NPPA legal ceiling price**. The model only reads;
code does every calculation, and when the reading is uncertain the app asks the user instead of answering.

Fine-tuned from [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) with **Adaption AutoScientist**
(run 6, LoRA r32, merged). The 2.6 GB [Q4_K_M GGUF](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b-GGUF)
runs on a laptop CPU in about 40 seconds per bill.

[![Watch the 3-minute demo](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/demo_thumbnail.png)](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/dawasaathi_demo.mp4)

## Results at a glance

**In one line:** on 101 real Indian pharmacy invoices never used to build it, including a 68-bill blind test fixed in advance, this 4B model reads 130 of 202 medicine lines right (its base: 28) and matches the largest models Adaption hosts, Qwen3.5-397B (133) and GLM-5.2 (127), while running on a laptop CPU.

Two sets of **real Indian pharmacy invoices that were never used to build the model** (a public CC BY 4.0
dataset). The bills, OCR text and labels are public as a benchmark: [Real Indian Pharmacy Invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices).
Every model gets the same OCR text and the same prompt, and the same code scores it:

- **Held-out, 33 bills:** labelled after run 6's training data was frozen.
- **Blind, 68 bills:** a fresh random sample from a part of the dataset we had never opened. The
  [protocol](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/data/real/BLIND_PROTOCOL.md) was
  committed first, then the labels' SHA-256, and only then was any model run. A person then checked every
  label against its image, without seeing any model output: 95 of 95 confirmed, 0 corrections.

| Medicine lines read right | Held-out (77 lines) | Blind (125 lines) | Both (202 lines) |
|---|---|---|---|
| Qwen3.5-4B untuned (our base) | 16 (21%) | 12 (10%) | 28 (14%) |
| **DawaSaathi run 6 (this model, 4B, laptop CPU)** | **55 (71%)** | **75 (60%)** | **130 (64%)** |
| Qwen3.5-397B (~100× larger) | 53 (69%) | 80 (64%) | 133 (66%) |
| GLM-5.2 | 46 (60%) | 81 (65%) | 127 (63%) |
| DeepSeek-V4.1-Flash | 39 (51%) | 71 (57%) | 110 (54%) |
| Gemma-4-26B-A4B | 43 (56%) | 63 (50%) | 106 (52%) |
| Gemma-4-31B | 35 (45%) | 68 (54%) | 103 (51%) |
| Qwen4-35B-A3B | 35 (45%) | 48 (38%) | 83 (41%) |

The hosted models are every model Adaption's inference API serves that answered (thinking off,
temperature 0). GLM-5.3-Flash scored below the untuned 4B model; it is in `results/significance.json`.

**What this shows:**
- **Fine-tuning works on real documents:** run 6 vs its own base, 130 vs 28 lines. On the blind set alone,
  65 lines only run 6 read right and 2 only the base did (exact McNemar p = 3×10⁻¹⁷); bills fully correct
  15 vs 1 (p = 0.0001). This is the comparison the protocol fixed in advance.
- **A 4B model on a laptop CPU matches the largest models Adaption hosts.** Against Qwen3.5-397B and
  GLM-5.2 the results are statistically level (blind: p = 0.46 and 0.34), and run 6 has the most lines
  right on the held-out set.
- **It beats the mid-size models:** GLM-5.2 is significantly behind on the held-out set (p = 0.02), and
  Qwen4-35B-A3B is behind on the blind set (p = 0.0001).

Bills fully correct / asked / confidently wrong on the blind set (68 bills): untuned 1 / 36 / 31,
**run 6 15 / 46 / 7**, Qwen3.5-397B 20 / 38 / 10, GLM-5.2 15 / 47 / 6. Run 6 is confidently wrong less
often than the 397B model: when unsure, it asks.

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
models end up closer than on raw reading. The brand catalogue covers 135 of the 202 real tablet lines; for
any other medicine the app says it cannot check it rather than guessing.

95% confidence intervals: Wilson for bills; for lines, a bootstrap that resamples whole bills. Everything is
in [`results/significance.json`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/results/significance.json).

![Real invoices](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/real_bills.png)

## Why a reader, and not a chatbot

A wrong number about someone's medicine is worse than no answer. So the model never calculates anything:

```
photo / PDF / text ─► OCR ─► reader (this model): JSON facts only
                              │
                              ▼
               checks in code: is every brand actually on the bill?  OCR look-alikes (0/O, 1/l)?
               dose codes (1-0-1) read by code · implausible price?  ──► if unsure, ASK THE USER
                              │
                              ▼
               rules engine: exact Jan Aushadhi match (same salt, strength, form, release),
               price per tablet, monthly saving, NPPA ceiling + GST  ──► fixed Hindi answer card
```

Every test outcome is one of three: **correct**, **asked the user**, or **confidently wrong** (a wrong
answer given without asking). The last one is the number that matters most.

## Results

All systems use the same rules engine and checks; only the reader changes. Held-out test messages use brands
never seen in training. Decoding is greedy (temperature 0), so every number below reproduces exactly.

### Real pharmacy invoices

Real distributor-to-chemist GST invoices from the [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset)
(Roboflow, CC BY 4.0). We labelled tablets and capsules from the **images**, not from OCR. Two sets of 33 bills:

- **Dev:** used to find run 5's failure.
- **Held-out:** labelled only after run 6's training data was frozen.

| Set | System | Bills correct / asked / confidently wrong | Lines read right |
|---|---|---|---|
| Held-out (33 bills, 77 lines) | Qwen3.5-4B untuned | 2 / 17 / 14 | 16 / 77 |
| | DawaSaathi run 5 | 0 / 24 / 9 | 3 / 77 |
| | **DawaSaathi run 6** | **12 / 15 / 6** | **55 / 77** |
| Dev (33 bills, 55 lines) | Qwen3.5-4B untuned | 3 / 12 / 18 | 12 / 55 |
| | DawaSaathi run 5 | 2 / 18 / 13 | 4 / 55 |
| | **DawaSaathi run 6** | **12 / 19 / 2** | **38 / 55** |

**What run 6 fixed.** Real Indian bills write the pack as "1*10" or "10's" (one strip of ten) and put the
number of strips in a Qty column. Our earlier synthetic bills wrote it the other way round ("10x2" = two
strips of ten). Run 5 had learned that backwards convention. On real invoices it mostly asked the user
instead of answering, so it was safe but useless. Run 6 fixed the convention in the old rows and added 1,500
invoices laid out like the real ones. Those invoices use only training brands; none of the test invoices'
text was used.

### Synthetic test sets, written the way real bills are

The synthetic tests were generated with the old backwards notation. So we rewrote only those number pairs,
in every version of each affected message (clean, typo, PDF, photo OCR, ten languages), and kept the labels
unchanged ([`notation_eval.py`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/dawasaathi/notation_eval.py)).
The table shows % correct / asked / confidently wrong, with a 95% interval on "correct":

| Test set | Qwen3.5-4B untuned | DawaSaathi run 5 | **DawaSaathi run 6** |
|---|---|---|---|
| Clean text (300) | 75.0 / 10.0 / 15.0 | 73.7 / 26.0 / 0.3 | **95.3 [92–97] / 4.3 / 0.3** |
| Typos and OCR noise (300) | 57.3 / 29.7 / 13.0 | 57.3 / 41.7 / 1.0 | **73.0 [68–78] / 26.3 / 0.7** |
| PDF invoices (120) | 82.5 / 6.7 / 10.8 | 40.8 / 59.2 / 0.0 | **97.5 [93–99] / 2.5 / 0.0** |
| Bill photos → OCR (173) | — | 50.9 / 46.8 / 2.3 | **86.7 [81–91] / 9.2 / 4.0** |
| Fresh bill photos, never inspected (173) | — | 51.4 / 45.7 / 2.9 | **89.0 [83–93] / 6.9 / 4.0** |
| Ten more Indian languages (1,351) | 69.9 / 20.6 / 9.5 | 65.5 / 33.3 / 1.2 | **70.6 [68–73] / 28.1 / 1.3** |

Run 6 is more often correct than run 5 on every set (exact McNemar, p < 0.0001). For languages, run 6 is
**not** more often correct than the untuned model (p = 0.59). Its gain there is safety: confident errors fall
from 9.5% to 1.3%. The photo sets have no untuned real-notation run.

**Old notation, for transparency.** On the original synthetic sets, run 5 is ahead in two ways:
- On clean text, PDF and noisy text, run 5 has 0–0.3% confident errors and run 6 has 2.7–9.2%.
- On languages, run 5 is correct 78.7% of the time and run 6 69.1%.

Those gaps come from bills written backwards compared with real Indian bills, which run 6 now reads the real
way. Both versions are in
[`results/real_notation.json`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/results/real_notation.json).

### Other tests

| Test set | Qwen3.5-4B untuned | DawaSaathi run 5 | **DawaSaathi run 6** |
|---|---|---|---|
| Realistic prescriptions, typed (150) | 44.0 / 28.0 / 28.0 | 79.3 / 20.7 / 0.0 | **80.7 / 19.3 / 0.0** |
| Realistic prescriptions, photos (150) | 28.7 / 34.7 / 36.7 | 61.3 / 32.0 / 6.7 | **62.0 / 31.3 / 6.7** |
| Real-world challenge (10: real brands, GST bill, Rx shorthand, Devanagari voice) | — | 80 / 20 / 0 | **90 / 10 / 0** |
| Real handwritten prescriptions (27; medicines found) | 0 / 25 / 2 (17 of 73) | 0 / 25 / 2 (32 of 73) | 0 / 24 / 3 (35 of 73) |

Baselines on clean text (old notation), from earlier runs:
- Gemma-4-31B answering end to end: **54% confidently wrong**.
- Qwen3.5-4B with four worked examples in the prompt: worse than with none (72.3% vs 82.3% correct).
- Qwen3.5-4B with reasoning on: never finished 88 of 100 messages within 4,096 tokens.

Fine-tuning beat both prompting and reasoning.

**Quantisation is free.** The Q4_K_M GGUF gave the same outcome as the full model on 118 of 120 messages.
In both differences, the full model asked and the GGUF answered correctly.

![Training curves](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/training_curves.png)

## Use

The prompt must be exactly the training instruction followed by the message, with thinking disabled.

```python
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

repo = "rajdeepsingh67/dawasaathi-reader-4b"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForImageTextToText.from_pretrained(repo, torch_dtype=torch.bfloat16, device_map="auto")

INSTRUCTION = (
    "You are the reader for DawaSaathi. Extract every medicine in the user's message (a pharmacy bill, "
    "a prescription or a voice note in Hindi, Hinglish or English). Output ONLY one JSON object:\n"
    '{"items": [{"brand": str, "pack_size": int|null, "strips": int|null, "units": int|null, '
    '"amount": float|null, "doses_per_day": int|null}]}\n'
    "brand = brand name and strength in English letters as printed on the strip (e.g. \"Telma 40\"), "
    "without Tab/Tablet/Cap. pack_size = tablets per strip or bottle. strips = number of strips bought. "
    "units = total tablets bought if the bill states it. amount = rupees paid for that medicine. "
    "doses_per_day = how many times a day it is taken. Use null for anything the message does not "
    "state. Never calculate, never guess, never add a medicine that is not in the message.\n\nUSER:\n"
)
message = "bhaiya mummy ki dawai hai telma chalis subah ek aur raat ko rosuvas das, dono ka patta 15 goli wala, " \
          "telma ka 123 aur rosuvas ka 292 rupay lagta hai"
text = tok.apply_chat_template([{"role": "user", "content": INSTRUCTION + message}], tokenize=False,
                               add_generation_prompt=True, enable_thinking=False)
ids = tok(text, return_tensors="pt").to(model.device)
out = model.generate(**ids, max_new_tokens=400, do_sample=False)
print(tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True))
# {"items": [{"brand": "Telma 40", "pack_size": 15, "strips": 1, "units": null, "amount": 123.0, "doses_per_day": 1},
#            {"brand": "Rosuvas 10", "pack_size": 15, "strips": 1, "units": null, "amount": 292.0, "doses_per_day": 1}]}
```

On a CPU, use the GGUF with llama.cpp (`llama-server -m dawasaathi-reader-4b-Q4_K_M.gguf`), sending the
prompt `<|im_start|>user\n{INSTRUCTION}{message}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n`
with temperature 0. Always run the output through the checks and rules engine
(`dawasaathi/pipeline.py`): the model reads; it does not decide.

The LoRA adapter alone is in `lora/`.

## Training

| | |
|---|---|
| Base | Qwen/Qwen3.5-4B (Apache-2.0) |
| Method | Adaption **AutoScientist** job `2c58e1c1-c467-46b9-b85a-b910fe4606c7`: instruction tuning, 3 search iterations. It chose LoRA r32 / α64 / dropout 0.05 on all linear layers (q, k, v, o, gate, up, down); the adapter is merged into the base. |
| Schedule | 4 epochs (120 steps), lr 1.5e-4, batch 8, cosine to 10%, 10% warm-up, gradient clipping 1.0, weight decay 0.01, loss on the answer only |
| Data | 8,578 rows: run 5's 7,078 rows (539 with the pack notation corrected) + 1,500 GST invoices in five real layouts (photo, clean, typo, PDF text) |
| Validation loss | 0.025 → 0.013 at step 96, 0.014 at the end. The released weights are the final checkpoint. |

**AutoScientist config of this model** (from the Adaption API; all six runs are in
[`results/autoscientist_runs.json`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/results/autoscientist_runs.json)):

```json
{"job_id": "2c58e1c1-c467-46b9-b85a-b910fe4606c7", "model": "Qwen/Qwen3.5-4B", "training_method": "instruction",
 "max_iterations": 3, "target_win_rate": 0.9, "best_win_rate": 0.7656,
 "dataset_id": "fb6c5b6b-2933-440b-8238-7e0451ca6ad8",
 "best_hyperparams": {"training_type": "lora", "lora_r": 32, "lora_alpha": 64, "lora_dropout": 0.05,
   "lora_trainable_modules": "k_proj,up_proj,o_proj,q_proj,down_proj,v_proj,gate_proj",
   "n_epochs": 4, "learning_rate": 1.5e-4, "batch_size": 8, "lr_scheduler_type": "cosine", "min_lr_ratio": 0.1,
   "warmup_ratio": 0.1, "max_grad_norm": 1.0, "weight_decay": 0.01, "train_on_inputs": false}}
```

**Six AutoScientist runs, all disclosed:**

| Run | Job | Base | Data | Hyperparameters | Iterations | AI-judge win rate vs base |
|---|---|---|---|---|---|---|
| 1 | `cf7357ff` | Gemma-4-31B | 10,000 messages → whole Hindi answer | platform default (LoRA r8) | 1 | 0.41 |
| 2 | `dc9b006a` | Qwen3.5-4B | 3,000 messages → JSON facts (reader) | set by us (LoRA r16, 2 epochs, lr 2e-4) | 1 | 0.83 |
| 3 | `448e13b1` | Qwen3.5-4B | + photo OCR, PDF text, typos | same as run 2 | 1 | 0.79 |
| 4 | `05bc4ebb` | Qwen3.5-4B | + 800 prescriptions, 1,004 Adaptive Data rephrasings | **searched**: LoRA r64, 6 epochs, lr 3e-5 | 3 | 0.83 |
| 5 | `7554b270` | Qwen3.5-4B | + 2,274 Adaptive Data rows in 10 languages | **searched**: LoRA r16, 3 epochs, lr 1e-4 | 3 | 0.77 |
| 6 | `2c58e1c1` | Qwen3.5-4B | + real invoice layouts, notation fixed (8,578 rows) | **searched**: LoRA r32, 4 epochs, lr 1.5e-4 | 3 | 0.77 |

What each run taught us:
1. Gemma-4-31B writing the whole answer was confidently wrong too often. So we split the work: a reader
   (the model) and the arithmetic (code).
2. A 4B reader on clean text worked.
3. Real OCR output from photos and PDFs made it robust to them.
4. Realistic prescriptions plus verified rephrasings brought confident errors on typed prescriptions to 0%.
5. Ten-language rows cut confident errors in those languages from 7.3% to about 1%.
6. Real invoices showed that runs 1–5 had learned a pack notation real bills don't use. Run 6 fixed it, and
   this is the release.

**Why the win rate is not our selection metric.** The platform's win rate is an AI judge comparing answers on
a sample of each run's *own* data. So it moves with the data mix, and repeated runs of one configuration
vary by a few points. We chose the release on our own tests, which score every run on the same messages
with exact rules.

**Adaption tools.**
- **AutoScientist** trained every run and searched the hyperparameters in runs 4–6.
- **Adaptive Data** rephrased the training messages and localized them into ten Indian languages (3,278
  verified rows). Every row passes our verifier (same numbers, same medicines, right script), and labels
  always come from our own facts.
- The 1,500 invoice rows in run 6 were generated directly. Their value is exact layout and notation, which
  rephrasing would put at risk.
- **Visualize** charted the run 6 training data. Each answer was checked against our own counts on the full
  data and matches within 2%. Questions, answers and checks: [`results/visualize/`](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/blob/main/code/results/visualize/README.md).

| AutoScientist's configuration for run 6 (job `2c58e1c1`) | Visualize: the 10 localized Indian languages in the run 6 data |
|---|---|
| ![AutoScientist config](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_6_autoscientist_config.png) | ![Scripts](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_2_languages.png) |
| **Dashboard: Adaptive Data and AutoScientist on each run** | **Visualize: invoice prompts carry more medicines** |
| ![Dashboard](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_4_dashboard.png) | ![Invoices](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/code/results/visualize/run6_3_invoices.png) |

## Reproduce

Everything in this card regenerates from the [code folder](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/tree/main/code) of this repo: code,
prediction files and evaluation scripts.

```bash
python -m dawasaathi.report           # synthetic test sets → results/results.json
python -m dawasaathi.notation_eval score   # real-notation table → results/real_notation.json
python -m dawasaathi.bills_eval score preds/run6/run6_real_bills_holdout.jsonl   # real invoices, held-out
python -m dawasaathi.bills_eval score preds/run6/run6_real_bills_blind.jsonl      # real invoices, blind
python -m dawasaathi.bills_e2e preds/run6/run6_real_bills_blind.jsonl           # final verdicts vs labels
python -m dawasaathi.impact           # Jan Aushadhi matches and savings on the real bills → results/impact.json
python -m dawasaathi.stats            # confidence intervals and paired tests → results/significance.json
python -m dawasaathi.figures          # figures in this card
```

Predictions were produced on Kaggle T4 GPUs with greedy decoding; the notebook scripts are in `code/kaggle/`.

## Scope and safe use

- **Information, not medical advice.** The app always tells the user to ask a doctor or pharmacist before
  changing a medicine. It only ever suggests an *exact* generic: same salt, strength, form and release.
- **Asks when unsure.** If a reading cannot be confirmed against the bill, the app asks the user instead of
  answering, and shows what it read so the user can correct it.
- The real-invoice tests use GST distributor invoices from a public dataset; retail receipts and
  handwritten prescriptions are read through the same pipeline.
- NPPA ceiling prices are revised every April; the engine uses the 2022 compendium with GST.
- Brand names come back in English letters, as the engine needs, even from Devanagari voice notes.

## Credits

- **Training:** fine-tuned with **AutoScientist by Adaption**; data adapted with Adaption **Adaptive Data**.
  Built for the Adaption Adaptive Intelligence Challenge.
- **Product and price data:** Pharmaceuticals & Medical Devices Bureau of India (PMBI, Jan Aushadhi) and the
  National Pharmaceutical Pricing Authority (NPPA), Government of India.
- **Brand compositions:** the community [Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset).
- **Real invoices:** [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset)
  (Roboflow docparse, CC BY 4.0).
