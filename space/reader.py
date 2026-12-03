"""The fine-tuned reader, served by llama.cpp on the Space's CPU.

Downloads the Q4_K_M GGUF from the Hub and a pinned llama.cpp release once, starts llama-server,
and turns one message into the model's raw JSON reading. The prompt is byte-for-byte the training
format (chat template with thinking disabled).
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download

from dawasaathi.extract_data import EXTRACT_INSTRUCTION

GGUF_REPO = os.environ.get("DAWA_GGUF_REPO", "rajdeepsingh67/dawasaathi-reader-4b-GGUF")
GGUF_FILE = "dawasaathi-reader-4b-Q4_K_M.gguf"
LLAMA_TAG = "b12903"
PORT = 8081
MAX_NEW_TOKENS = 400
CACHE = Path(os.environ.get("DAWA_CACHE", "/tmp/dawasaathi"))
TEMPLATE = "<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"

_server: subprocess.Popen | None = None


def llama_server() -> Path:
    """Path to llama-server: $LLAMA_SERVER if set, else the pinned release for this OS."""
    if os.environ.get("LLAMA_SERVER"):
        return Path(os.environ["LLAMA_SERVER"])
    windows = platform.system() == "Windows"
    name = "llama-server.exe" if windows else "llama-server"
    asset = f"llama-{LLAMA_TAG}-bin-{'win-cpu-x64.zip' if windows else 'ubuntu-x64.tar.gz'}"
    folder = CACHE / f"llama-{LLAMA_TAG}"
    found = next(folder.rglob(name), None) if folder.exists() else None
    if found:
        return found
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / asset
    urllib.request.urlretrieve(f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}/{asset}", archive)
    if asset.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
    else:
        with tarfile.open(archive) as t:
            t.extractall(folder, filter="data")
    binary = next(folder.rglob(name))
    binary.chmod(0o755)
    return binary


def start() -> None:
    global _server
    if _server is not None and _server.poll() is None:
        return
    model = os.environ.get("DAWA_GGUF") or hf_hub_download(GGUF_REPO, GGUF_FILE, token=os.environ.get("HF_TOKEN"))
    binary = llama_server()
    env = {**os.environ, "LD_LIBRARY_PATH": f"{binary.parent}:{os.environ.get('LD_LIBRARY_PATH', '')}"}
    _server = subprocess.Popen([str(binary), "-m", model, "-c", "4096", "-t", str(os.cpu_count() or 2),
                                "--port", str(PORT), "--host", "127.0.0.1"], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(300):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
                if json.loads(r.read()).get("status") == "ok":
                    return
        except OSError:
            time.sleep(1)
    raise RuntimeError("llama-server did not start")


def read(message: str) -> tuple[str, float]:
    """(raw model output, seconds). Greedy decoding, like the evaluation."""
    start()
    body = {"prompt": TEMPLATE.format(EXTRACT_INSTRUCTION + message), "n_predict": MAX_NEW_TOKENS,
            "temperature": 0, "cache_prompt": True}
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    began = time.time()
    with urllib.request.urlopen(request, timeout=600) as r:
        return json.loads(r.read())["content"], time.time() - began
