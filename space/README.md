---
title: DawaSaathi · दवा साथी
emoji: 💊
colorFrom: green
colorTo: blue
sdk: gradio
app_file: app.py
pinned: true
license: apache-2.0
short_description: Hindi medicine-bill checker: Jan Aushadhi generic, saving, overcharge
models:
  - rajdeepsingh67/dawasaathi-reader-4b
  - rajdeepsingh67/dawasaathi-reader-4b-GGUF
---

# दवा साथी · DawaSaathi

Upload a photo or PDF of a medicine bill or prescription, or type it in Hindi, Hinglish or English.
DawaSaathi tells you, in Hindi, whether the **exact same medicine** (same salt, strength and form) is
sold at a Jan Aushadhi store, how much you would save in a month, and whether you were charged more
than the **NPPA legal ceiling price** (with the helpline 1800-111-255).

How it works:

1. **OCR**: photos are read with RapidOCR; PDFs from their text layer.
2. **Reader**: [dawasaathi-reader-4b](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b), a
   Qwen3.5-4B fine-tuned with Adaption AutoScientist, turns the text into JSON facts only. It runs here on a
   CPU (Q4_K_M GGUF, llama.cpp).
3. **Checks in code**: every brand the model returns must be on the bill; OCR look-alikes, dose codes
   (1-0-1) and implausible prices are handled by code. When something is uncertain, the app **asks you**.
4. **Rules engine**: matches, prices, savings and overcharges are computed from PMBI and NPPA data,
   never by the model.

You can edit every fact the model read and recompute the card. Nothing is stored.

⚕️ Information, not medical advice. Ask your doctor or pharmacist before changing any medicine.
