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
  - jan-aushadhi
  - lora
  - adaption
  - autoscientist
datasets:
  - rajdeepsingh67/dawasaathi-reader-data
---

# DawaSaathi Reader 4B · दवा साथी

**Reads Indian medicine bills, prescriptions and voice notes, including phone photos and PDFs, and returns
only the facts printed on them as JSON.** It is the "reader" half of
[DawaSaathi](https://www.kaggle.com/code/rjdpsk/dawasaathi-demo-medicine-bill-checker), a Hindi assistant that tells families
whether the exact same medicine is sold at a government **Jan Aushadhi** store, how much they would save each
month, and whether they were charged above the **NPPA legal ceiling price**.

Fine-tuned from [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) with **Adaption AutoScientist**
(run 5: LoRA r16, merged). A 2.7 GB [Q4_K_M GGUF](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b-GGUF)
runs on a laptop CPU.

![Confidently wrong answers by system](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/resolve/main/headline.png)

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

The headline metric is therefore **"confidently wrong"**: the share of messages where the system gives a
wrong answer *without* asking. Every outcome is one of: correct, asked the user, or confidently wrong.

## Results

All systems use the same rules engine and the same checks; only the reader changes. Held-out messages use
brands never seen in training. 95% bootstrap confidence intervals.

| Test set | System | Correct | Asked user | **Confidently wrong** |
|---|---|---|---|---|
| **Clean text** (300) | Gemma-4-31B answering end-to-end (100 msgs) | 46.0% | 0% | **54.0%** [44–64] |
| | Qwen3.5-4B untuned | 82.3% | 11.3% | **6.3%** [3.7–9.3] |
| | Qwen3.5-4B + 4 worked examples in the prompt | 72.3% | 20.3% | **7.3%** [4.7–10.3] |
| | Qwen3.5-4B untuned, reasoning on (first 100) | 11% | 89% | **0%** (88 of 100 never finished) |
| | **DawaSaathi reader (this model)** | **95.7%** [93.3–97.7] | 4.3% | **0.0%** [0–0] |
| **Bill photos → OCR** (173, fresh renders never inspected during development) | Qwen3.5-4B untuned ¹ | 56.1% | 26.0% | **17.9%** [12.7–23.7] |
| | **DawaSaathi reader (this model)** | **85.0%** [79.8–90.2] | 11.6% | **3.5%** [1.2–6.4] |
| **Realistic prescriptions** (150 typed / 150 photos: clinic headers, vitals, SOS, 1-0-1 codes) | Qwen3.5-4B untuned | 44.0% / 28.7% | 28.0% / 34.7% | **28.0% / 36.7%** |
| | **DawaSaathi reader (this model)** | **79.3% / 61.3%** | 20.7% / 32.0% | **0.0% / 6.7%** |
| **PDF invoices** (120) | Qwen3.5-4B untuned | 83.3% | 8.3% | **8.3%** |
| | **DawaSaathi reader (this model)** | **96.7%** | 3.3% | **0.0%** |
| **Typos and OCR noise** (300) | Qwen3.5-4B untuned | 61.7% | 30.3% | **8.0%** |
| | **DawaSaathi reader (this model)** | **72.0%** | 27.7% | **0.3%** [0–1] |
| **Ten more Indian languages** (1,351; never in runs 1–4) | Qwen3.5-4B untuned | 72.0% | 20.7% | **7.3%** |
| | **DawaSaathi reader (this model)** | **78.7%** | 20.1% | **1.2%** |
| **Real handwritten prescriptions** (27, per prescription) | Qwen3.5-4B untuned | 0 | 25 | **2** (17 of 73 medicines found) |
| | **DawaSaathi reader (this model)** | 0 | 25 | **2** (**32 of 73** found) |
| **Real-world challenge** (10: real brands, GST bill, Rx shorthand, Devanagari voice) | Gemma-4-31B end-to-end | 70% | 0% | **30%** |
| | **DawaSaathi reader (this model)** | **80%** | 20% | **0%** |

¹ The untuned photo run used the older OCR engine; this model is scored with PP-OCRv5, as deployed.

- **Fine-tuning beat prompting and reasoning.** Four worked examples made the untuned model *worse* (72.3%
  vs 82.3%), and with reasoning on it ran out of its 4,096-token budget on 88 of 100 clean messages
  (about 69 s each on a T4; this model writes about 80 tokens).
- **Realistic prescriptions were the biggest win.** Confidently wrong answers fell from 28.0% to 0% typed and
  from 36.7% to 6.7% on photos.
- **Ten languages without native data.** Fine-tuning on Hindi, Hinglish and English alone cut confident
  errors in Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Punjabi, Odia and Urdu from 7.3%
  to about 1%. Most remaining questions are spelling confirmations of transliterated brand names; accepting
  the suggestion gives the right card in 173 of 272 cases.
- **Quantisation is almost free.** The Q4_K_M GGUF gave the same outcome as the full model on 125 of 130
  messages; the 5 differences are all "correct" becoming "asked", never a new confident error.
- Per-style results and every prediction file are in the
  [GitHub repo](https://github.com/RajdeepKushwaha5/DawaSaathi) (`results/`, `preds/`).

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
| Method | Adaption **AutoScientist** (job `7554b270-e047-47ef-a83b-99954008f155`), instruction tuning, 3 search iterations; it chose LoRA r16 / α32 / dropout 0.05 on all linear layers (q, k, v, o, gate, up, down), merged |
| Schedule | 3 epochs, lr 1e-4, cosine to 5%, 5% warm-up, gradient clipping 1.0, weight decay 0.01; loss on the answer only |
| Data | 7,078 rows: run 3's 3,000 messages (clean, phone-photo OCR, PDF text, typos), 800 realistic prescriptions, 1,004 Adaptive Data rephrasings that passed our fact verifier, and 2,274 verified rows localized into 10 Indian languages |
| Validation loss | 0.031 → 0.019 over training |

**AutoScientist config of this model** (from the Adaption API; all five runs are in
[`results/autoscientist_runs.json`](https://github.com/RajdeepKushwaha5/DawaSaathi/blob/main/results/autoscientist_runs.json)):

```json
{"job_id": "7554b270-e047-47ef-a83b-99954008f155", "model": "Qwen/Qwen3.5-4B", "training_method": "instruction",
 "max_iterations": 3, "target_win_rate": 0.9, "best_win_rate": 0.7735,
 "column_mapping": {"prompt": "original_prompt", "completion": "original_completion"},
 "best_hyperparams": {"training_type": "lora", "lora_r": 16, "lora_alpha": 32, "lora_dropout": 0.05,
   "lora_trainable_modules": "q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj",
   "n_epochs": 3, "learning_rate": 1e-4, "batch_size": "max", "lr_scheduler_type": "cosine", "min_lr_ratio": 0.05,
   "warmup_ratio": 0.05, "max_grad_norm": 1.0, "weight_decay": 0.01, "train_on_inputs": false}}
```

**Five AutoScientist runs, all disclosed:**

| Run | Job | Base | Data | Hyperparameters | Iterations | AI-judge win rate vs base |
|---|---|---|---|---|---|---|
| 1 | `cf7357ff` | Gemma-4-31B | 10,000 messages → whole Hindi answer | platform default (LoRA r8) | 1 | 0.41 |
| 2 | `dc9b006a` | Qwen3.5-4B | 3,000 messages → JSON facts (reader) | set by us (LoRA r16, 2 epochs, lr 2e-4) | 1 | 0.83 |
| 3 | `448e13b1` | Qwen3.5-4B | + photo OCR, PDF text, typos | same as run 2 | 1 | 0.79 |
| 4 | `05bc4ebb` | Qwen3.5-4B | + 800 prescriptions, 1,004 Adaptive Data rephrasings (4,804 rows) | **searched by AutoScientist**: LoRA r64, 6 epochs, lr 3e-5 | 3 | 0.83 |
| 5 | `7554b270` | Qwen3.5-4B | + 2,274 Adaptive Data rows in 10 languages (7,078 rows) | **searched by AutoScientist**: LoRA r16, 3 epochs, lr 1e-4 | 3 | 0.77 |

What each run taught us:
1. Run 1 trained Gemma-4-31B to write the whole Hindi answer. It was confidently wrong too often, so we split the task into a reader (model) and the arithmetic (code).
2. Run 2 trained Qwen3.5-4B as a reader on clean text.
3. Run 3 added real OCR output from rendered bill photos and PDFs.
4. Run 4 added realistic prescriptions and verified Adaptive Data rephrasings: confident errors on realistic prescriptions fell from 11.3% (run 3) to 0%.
5. Run 5 (this model) added the ten-language rows. It matches run 4 within the margin of error on every test and makes slightly fewer confident errors, so it is the release.

The platform's win rate is judged on a sample of each run's own data, so it is not comparable across runs:
run 5's sample includes ten languages, which is harder. We chose the release by our own held-out tests above,
which use the same messages for every run.

**Adaption tools.** AutoScientist trained every run; in runs 4 and 5 it also searched the hyperparameters. **Adaptive Data**
rephrased and localized the training messages; in our audit it changed a fact in about half of rephrased
rows and sometimes mixed scripts, so every row passes our verifier (same numbers, same medicines, right
script) and labels always come from our own facts. **Visualize** was used to explore the training data
(notes and screenshots in the repo).

## Limitations and safety

- **Information, not medical advice.** The app always tells the user to ask a doctor or pharmacist before
  changing a medicine, and it only ever suggests an *exact* generic (same salt, strength, form and release).
- Photo accuracy is limited by OCR: when OCR drops a line, the app shows what it read and lets the user add
  the missing medicine. About 1 bill photo in 9 ends in a question rather than an answer.
- The training messages are synthetic (real brands, compositions and official prices; generated purchases).
  Handwriting was simulated with handwriting fonts; on 27 real handwritten prescriptions the app asks on 25.
- NPPA ceiling prices are revised every April; the engine uses the 2022 compendium with GST.
- The model reads Devanagari voice notes but brand names come back in English letters, as the engine needs.

## Credits

Product and price data: **Pharmaceuticals & Medical Devices Bureau of India (PMBI, Jan Aushadhi)** and the
**National Pharmaceutical Pricing Authority (NPPA)**, Government of India. Brand compositions: the community
[Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset). Built for the Adaption
Adaptive Intelligence Challenge.
