---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
language:
  - hi
  - en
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
[DawaSaathi](https://huggingface.co/spaces/rajdeepsingh67/dawasaathi), a Hindi assistant that tells families
whether the exact same medicine is sold at a government **Jan Aushadhi** store, how much they would save each
month, and whether they were charged above the **NPPA legal ceiling price**.

Fine-tuned from [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) with **Adaption AutoScientist**
(LoRA r16, merged). A 2.7 GB [Q4_K_M GGUF](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b-GGUF)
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
| | **DawaSaathi reader (this model)** | **97.7%** [96–99] | 2.3% | **0.0%** [0–0] |
| **Bill photos → OCR** (173, fresh renders never inspected during development) | Qwen3.5-4B untuned | 56.1% | 26.0% | **17.9%** [12.7–23.7] |
| | DawaSaathi run 2 (clean text only) | 67.1% | 20.8% | **12.1%** [7.5–16.8] |
| | **DawaSaathi reader (this model)** | **80.3%** [74.6–86.1] | 15.6% | **4.0%** [1.2–6.9] |
| **PDF invoices** (120) | Qwen3.5-4B untuned | 83.3% | 8.3% | **8.3%** |
| | **DawaSaathi reader (this model)** | **98.3%** | 1.7% | **0.0%** |
| **Typos and OCR noise** (300) | Qwen3.5-4B untuned | 61.7% | 30.3% | **8.0%** |
| | **DawaSaathi reader (this model)** | **73.0%** | 26.7% | **0.3%** [0–1] |
| **Real-world challenge** (10: real brands, GST bill, Rx shorthand, Devanagari voice) | Gemma-4-31B end-to-end | 70% | 0% | **30%** |
| | **DawaSaathi reader (this model)** | **90%** | 10% | **0%** |

- **Fine-tuning beat prompting.** Four worked examples in the prompt made the untuned model *worse* (72.3% vs 82.3%).
- **Training on real document noise mattered.** On bill photos, run 3 cut confidently wrong answers from
  12.1% to 4.0%. The code checks added a little: 8 → 7 of 173 photos.
- **Quantisation is almost free.** The Q4_K_M GGUF gave the same outcome as the full model on 127 of 130
  messages (identical on clean text and the challenge set; 2 more photo errors in 60).
- Per-style results (bills, prescriptions, Hinglish, Hindi), the noisy and PDF slices, and every prediction
  file are in the [GitHub repo](https://github.com/RajdeepKushwaha5/DawaSaathi) (`results/`, `preds/`).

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
| Method | Adaption **AutoScientist**, instruction tuning, LoRA r16 / α32 / dropout 0.05 on all linear layers, merged |
| Schedule | 2 epochs, lr 2e-4, cosine to 10%, 3% warm-up, gradient clipping 1.0, batch 8; loss on the answer only |
| Data | [dawasaathi-reader-data](https://huggingface.co/datasets/rajdeepsingh67/dawasaathi-reader-data): 3,000 messages: 1,458 clean, 548 phone-photo OCR, 129 PDF text layers, 865 typo/OCR-noise |
| Final validation loss | 0.018 (no overfitting: see curves) |

**Three runs, all disclosed:**
1. Run 1 trained Gemma-4-31B to write the whole Hindi answer. The AI-judge win rate was 0.41 and it was confidently wrong too often, so we split the task into reader + code.
2. Run 2 trained Qwen3.5-4B as a reader on clean text (AI-judge win rate 0.83).
3. Run 3 (this model) used the same messages plus real OCR output from rendered bill photos and PDFs (win rate 0.79 on its harder held-out set; better on every photo metric above).

**Adaption tools.** AutoScientist trained all three runs. **Adaptive Data** checked run 2's data: the
original pairs came back 3,000/3,000 identical (no duplicates or defects), but its enhanced completions changed a fact
in 29% of rows, so we trained on the originals; see the dataset card. **Visualize** was used to explore the
dataset and the runs (screenshots in the repo).

## Limitations and safety

- **Information, not medical advice.** The app always tells the user to ask a doctor or pharmacist before
  changing a medicine, and it only ever suggests an *exact* generic (same salt, strength, form and release).
- Photo accuracy is limited by OCR: when OCR drops a line, the app shows what it read and lets the user add
  the missing medicine. About 1 photo in 6 ends in a question rather than an answer.
- The training messages are synthetic (real brands, compositions and official prices; generated purchases).
  Handwriting was simulated with handwriting fonts, not real doctors' handwriting.
- NPPA ceiling prices are revised every April; the engine uses the 2022 compendium with GST.
- The model reads Devanagari voice notes but brand names come back in English letters, as the engine needs.

## Credits

Product and price data: **Pharmaceuticals & Medical Devices Bureau of India (PMBI, Jan Aushadhi)** and the
**National Pharmaceutical Pricing Authority (NPPA)**, Government of India. Brand compositions: the community
[Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset). Built for the Adaption
Adaptive Intelligence Challenge.
