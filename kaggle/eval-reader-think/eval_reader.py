"""DawaSaathi reader evaluation on a free Kaggle GPU.

Runs a reader model (base Qwen3.5-4B, or base + the AutoScientist LoRA adapter) on the extraction
prompts and writes one predictions file per test set. Scoring happens offline with
`python -m dawasaathi.neuro_eval score ... --mode neuro`, so every number is reproducible.
"""

import glob
import json
import os
import subprocess
import sys
import time

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=4.57", "peft", "accelerate"], check=True)

import torch  # noqa: E402
from transformers import AutoModelForImageTextToText, AutoTokenizer  # noqa: E402

MODEL_ID = "Qwen/Qwen3.5-4B"
ADAPTER_GLOB = "/kaggle/input/**/adapter_config.json"     # present only when an adapter dataset is attached
TAG = "basethink"
BATCH, MAX_NEW = 8, 4096          # thinking mode: room for the reasoning, then the JSON
LIMIT = 100
INPUTS = sorted(glob.glob("/kaggle/input/**/*.jsonl", recursive=True))
SETS = {"val300_inputs.jsonl": "val300", "val300_noisy_inputs.jsonl": "val300_noisy",
        "val300_fewshot_inputs.jsonl": "val300_fewshot", "val_photo_inputs.jsonl": "val_photo",
        "val_pdf_inputs.jsonl": "val_pdf", "challenge_inputs.jsonl": "challenge",
        "val_photo_b_inputs.jsonl": "val_photo_b",
        "val_photo_v5_inputs.jsonl": "val_photo_v5", "val_photo_b_v5_inputs.jsonl": "val_photo_b_v5",
        "real_rx_inputs.jsonl": "real_rx", "val_rx2_clean_inputs.jsonl": "val_rx2_clean", "val_rx2_photo_inputs.jsonl": "val_rx2_photo",
        "val_lang_inputs.jsonl": "val_lang"}
WANT = {"basethink": {"val300", "val_photo_b_v5", "real_rx"}}   # untuned Qwen WITH reasoning

tok = AutoTokenizer.from_pretrained(MODEL_ID, padding_side="left")
model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, torch_dtype=torch.float32, device_map="auto")
adapters = glob.glob(ADAPTER_GLOB, recursive=True)
if adapters:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, os.path.dirname(adapters[0]))
    lora_layers = sum(1 for n, _ in model.named_modules() if n.endswith("lora_A"))
    print("LoRA modules attached:", lora_layers, flush=True)
    loaded = sum(float(p.abs().sum()) for n, p in model.named_parameters() if "lora_B" in n)
    print("sum |lora_B| (0 means weights did not load):", loaded, flush=True)
    assert lora_layers > 0 and loaded > 0, "adapter did not attach"
    TAG = TAG or next((t for t in ("run4", "run3") if t in adapters[0]), "finetuned")
TAG = TAG or "base"
model.eval()
print("model:", MODEL_ID, "| adapter:", adapters[:1], "| tag:", TAG, "| inputs:", INPUTS, flush=True)


def render(prompt: str) -> str:
    messages = [{"role": "user", "content": prompt}]
    return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=True)


for path in INPUTS:
    name = SETS.get(os.path.basename(path))
    if name not in WANT[TAG]:
        continue
    rows = [json.loads(line) for line in open(path, encoding="utf-8")][:LIMIT]
    out_path = f"/kaggle/working/{TAG}_{name}.jsonl"
    start = time.time()
    with open(out_path, "w", encoding="utf-8") as out:
        for i in range(0, len(rows), BATCH):
            batch = rows[i: i + BATCH]
            enc = tok([render(r["prompt"]) for r in batch], return_tensors="pt", padding=True).to(model.device)
            started = time.time()
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False, pad_token_id=tok.pad_token_id)
            elapsed = time.time() - started
            for r, seq in zip(batch, gen[:, enc["input_ids"].shape[1]:]):
                text = tok.decode(seq, skip_special_tokens=True)
                answer = text.split("</think>")[-1]                       # score only what comes after the reasoning
                tokens = int((seq != tok.pad_token_id).sum())
                out.write(json.dumps({"id": r["id"], "prediction": answer, "tokens": tokens, "batch_seconds": round(elapsed, 1),
                                      "reasoning": text[:4000]}, ensure_ascii=False) + "\n")
            out.flush()
            print(f"{name}: {min(i + BATCH, len(rows))}/{len(rows)}  {time.time() - start:.0f}s", flush=True)
    print("wrote", out_path, flush=True)
