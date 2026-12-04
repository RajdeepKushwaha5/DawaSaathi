"""DawaSaathi release build on a Kaggle CPU box (30 GB RAM). No credentials: everything is written
to the notebook output and published from the author's machine.

1. merge the run-3 LoRA into Qwen/Qwen3.5-4B (bf16)            -> /kaggle/working/merged
2. convert to GGUF and quantize to Q4_K_M with llama.cpp        -> /kaggle/working/*.gguf
3. measure Q4_K_M on a plain 4-core CPU (what the free demo Space has): speed and accuracy
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

BASE = "Qwen/Qwen3.5-4B"
WORK, OUT = "/tmp/release", "/kaggle/working"
MERGED = f"{OUT}/merged"
LLAMA = f"{WORK}/llama.cpp"
QUANTS = ("Q4_K_M",)
EVAL_SETS = {"challenge_inputs.jsonl": ("challenge", 10), "val300_inputs.jsonl": ("val300", 60),
             "val_photo_b_v5_inputs.jsonl": ("val_photo_b_v5", 60)}


def sh(cmd: str) -> None:
    print("$", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True)


def stage(name):
    def wrap(fn):
        def run(*args):
            start = time.time()
            print(f"\n===== {name}", flush=True)
            try:
                result = fn(*args)
                print(f"===== {name}: OK in {time.time() - start:.0f}s", flush=True)
                return result
            except Exception:
                traceback.print_exc()
                print(f"===== {name}: FAILED", flush=True)
                return None
        return run
    return wrap


def find(pattern: str) -> str:
    return glob.glob(f"/kaggle/input/**/{pattern}", recursive=True)[0]


sh(f"{sys.executable} -m pip install -q -U 'transformers>=4.57' peft accelerate huggingface_hub sentencepiece kaggle")
sh("df -h /tmp /kaggle/working | cat; nproc; free -g")
os.makedirs(WORK, exist_ok=True)
ADAPTER = os.path.dirname(find("adapter_config.json"))


@stage("1. merge LoRA into the base model")
def merge() -> bool:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForImageTextToText, AutoProcessor, AutoTokenizer

    base = AutoModelForImageTextToText.from_pretrained(BASE, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
    model = PeftModel.from_pretrained(base, ADAPTER)
    lora = sum(1 for n, _ in model.named_modules() if n.endswith("lora_A"))
    print("LoRA modules:", lora, flush=True)
    assert lora > 0, "adapter did not attach"
    model = model.merge_and_unload()
    model.save_pretrained(MERGED, safe_serialization=True, max_shard_size="2GB")
    AutoProcessor.from_pretrained(BASE).save_pretrained(MERGED)
    shutil.copy(f"{ADAPTER}/chat_template.jinja", f"{MERGED}/chat_template.jinja")   # the template it was trained with

    tok = AutoTokenizer.from_pretrained(MERGED)                                     # smoke test: one real bill
    prompt = json.loads(open(find("challenge_inputs.jsonl")).readline())["prompt"]
    text = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False,
                                   add_generation_prompt=True, enable_thinking=False)
    ids = tok(text, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**ids, max_new_tokens=200, do_sample=False)
    print("merged model says:", tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True), flush=True)
    del model, base
    shutil.rmtree(os.path.expanduser("~/.cache/huggingface/hub"), ignore_errors=True)   # free disk for GGUF
    return True


@stage("2. convert to GGUF and quantize")
def gguf() -> dict[str, str]:
    sh(f"git clone -q --depth 1 https://github.com/ggml-org/llama.cpp {LLAMA}")
    sh(f"{sys.executable} -m pip install -q {LLAMA}/gguf-py")
    full = f"{WORK}/dawasaathi-reader-4b-bf16.gguf"
    sh(f"{sys.executable} {LLAMA}/convert_hf_to_gguf.py {MERGED} --outfile {full} --outtype bf16")
    sh(f"cmake -S {LLAMA} -B {LLAMA}/build -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release > /dev/null")
    sh(f"cmake --build {LLAMA}/build --target llama-quantize llama-server -j{os.cpu_count()} > /dev/null")
    files = {}
    for quant in QUANTS:
        files[quant] = f"{OUT}/dawasaathi-reader-4b-{quant}.gguf"
        sh(f"{LLAMA}/build/bin/llama-quantize {full} {files[quant]} {quant} > /dev/null 2>&1")
    os.remove(full)
    sh(f"ls -la {OUT}/*.gguf")
    return files


def complete(prompt_text: str) -> str:
    body = json.dumps({"prompt": prompt_text, "n_predict": 400, "temperature": 0, "cache_prompt": False}).encode()
    req = urllib.request.Request("http://127.0.0.1:8080/completion", body, {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())["content"]


@stage("3. Q4_K_M on a 4-core CPU: speed and accuracy")
def cpu_eval(files: dict[str, str]) -> None:
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MERGED)
    server = subprocess.Popen([f"{LLAMA}/build/bin/llama-server", "-m", files["Q4_K_M"], "-c", "4096", "-t", "4",
                               "--port", "8080"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(120):
        try:
            if json.loads(urllib.request.urlopen("http://127.0.0.1:8080/health").read()).get("status") == "ok":
                break
        except Exception:
            time.sleep(2)
    timing = {}
    for name, (label, limit) in EVAL_SETS.items():
        rows = [json.loads(line) for line in open(find(name))][:limit]
        seconds = []
        with open(f"{OUT}/q4_{label}.jsonl", "w") as out:
            for r in rows:
                text = tok.apply_chat_template([{"role": "user", "content": r["prompt"]}], tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
                start = time.time()
                prediction = complete(text)
                seconds.append(time.time() - start)
                out.write(json.dumps({"id": r["id"], "prediction": prediction}, ensure_ascii=False) + "\n")
        timing[label] = {"n": len(rows), "mean_s": round(sum(seconds) / len(seconds), 1), "max_s": round(max(seconds), 1)}
        print(label, timing[label], flush=True)
    json.dump(timing, open(f"{OUT}/q4_timing.json", "w"), indent=1)
    server.terminate()



if merge():
    quantized = gguf()
    if quantized:
        cpu_eval(quantized)
sh(f"du -sh {OUT}/* | cat")
print("RELEASE BUILD DONE", flush=True)
