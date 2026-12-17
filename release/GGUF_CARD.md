---
license: apache-2.0
base_model: rajdeepsingh67/dawasaathi-reader-4b
base_model_relation: quantized
tags:
  - gguf
  - llama.cpp
  - healthcare
  - india
  - information-extraction
  - adaption
  - autoscientist
---

# DawaSaathi Reader 4B · GGUF (Q4_K_M)

This is the 2.6 GB Q4_K_M quantisation of
[rajdeepsingh67/dawasaathi-reader-4b](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b) (run 6). That
model is a Qwen3.5-4B fine-tuned with **Adaption AutoScientist** to read Indian medicine bills, invoices,
prescriptions and voice notes into JSON facts.

- **Same answers as full precision.** On 120 held-out messages, it gave the same outcome as the bf16 model on
  118. In the other 2, the full model asked the user and this file answered correctly.
- **Runs on a CPU.** About 40 s per bill on a 4-core CPU (llama.cpp, Kaggle CPU notebook).

```bash
llama-server -m dawasaathi-reader-4b-Q4_K_M.gguf --ctx-size 4096
```

Send the training instruction followed by the message, with thinking disabled, at temperature 0:

```
<|im_start|>user\n{INSTRUCTION}{message}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n
```

The exact instruction, results, limitations and credits are in the
[main model card](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b). Always pass the output through
the checks and rules engine in the [code folder](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b/tree/main/code) of the model repo
(`dawasaathi/pipeline.py`): the model reads; code decides.

Built with `llama.cpp` (`convert_hf_to_gguf.py` → `llama-quantize Q4_K_M`) on a Kaggle GPU; the script is
`code/kaggle/release/` in the model repo. Fine-tuned with AutoScientist by Adaption.
