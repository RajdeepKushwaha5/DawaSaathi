| System | n | Correct % [95% CI] | Asked user % | **Confidently wrong %** [95% CI] |
|---|---|---|---|---|
| Gemma-4-31B end-to-end (base) | 100 | 46.0 [36.0–56.0] | 0.0 | **54.0** [44.0–64.0] |
| Gemma-4-31B reader + engine (base) | 100 | 95.0 [90.0–99.0] | 5.0 | **0.0** [0.0–0.0] |
| Qwen3.5-4B reader + engine (base, zero-shot) | 300 | 82.3 [77.7–86.7] | 11.3 | **6.3** [3.7–9.3] |
| Qwen3.5-4B reader + engine (base, 4-shot prompt) | 300 | 71.7 [67.0–77.0] | 21.7 | **6.7** [4.0–9.7] |
| Qwen3.5-4B reader + engine (FINE-TUNED) | 300 | 98.0 [96.3–99.3] | 2.0 | **0.0** [0.0–0.0] |
| NOISY: Qwen3.5-4B base zero-shot | 300 | 61.7 [56.0–67.0] | 30.3 | **8.0** [5.0–11.3] |
| NOISY: Qwen3.5-4B FINE-TUNED | 300 | 76.7 [71.7–81.0] | 23.3 | **0.0** [0.0–0.0] |
| Qwen3.5-4B reader + engine (RUN 3, docs-trained) | 300 | 97.7 [96.0–99.0] | 2.3 | **0.0** [0.0–0.0] |
| NOISY: Qwen3.5-4B RUN 3 | 300 | 73.0 [68.0–77.7] | 26.7 | **0.3** [0.0–1.0] |
| PHOTO->OCR: Qwen3.5-4B base zero-shot | 173 | 59.0 [51.4–65.9] | 21.4 | **19.7** [13.9–26.0] |
| PHOTO->OCR: Qwen3.5-4B run 2 | 173 | 64.7 [57.2–71.1] | 23.7 | **11.6** [6.9–16.2] |
| PHOTO->OCR: Qwen3.5-4B RUN 3 | 173 | 79.8 [72.8–85.5] | 16.8 | **3.5** [1.2–6.4] |
| FRESH PHOTO (untouched): Qwen3.5-4B base zero-shot | 173 | 56.1 [48.6–63.6] | 26.0 | **17.9** [12.7–23.7] |
| FRESH PHOTO (untouched): Qwen3.5-4B run 2 | 173 | 67.1 [60.1–74.6] | 22.0 | **11.0** [6.9–15.6] |
| FRESH PHOTO (untouched): Qwen3.5-4B RUN 3 | 173 | 80.3 [74.6–86.1] | 15.6 | **4.0** [1.2–6.9] |
| PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3 | 173 | 85.5 [80.3–90.8] | 13.9 | **0.6** [0.0–1.7] |
| FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3 | 173 | 86.1 [80.9–90.8] | 10.4 | **3.5** [1.2–6.4] |
| PDF: Qwen3.5-4B base zero-shot | 120 | 83.3 [76.7–90.0] | 8.3 | **8.3** [3.3–13.3] |
| PDF: Qwen3.5-4B run 2 | 120 | 99.2 [96.7–100.0] | 0.8 | **0.0** [0.0–0.0] |
| PDF: Qwen3.5-4B RUN 3 | 120 | 98.3 [95.8–100.0] | 1.7 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B RUN 3 | 10 | 90.0 [70.0–100.0] | 10.0 | **0.0** [0.0–0.0] |
| CHALLENGE: Gemma-4-31B end-to-end (base) | 10 | 70.0 [40.0–100.0] | 0.0 | **30.0** [0.0–60.0] |
| CHALLENGE: Qwen3.5-4B base zero-shot | 10 | 70.0 [40.0–100.0] | 30.0 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B FINE-TUNED | 10 | 100.0 [100.0–100.0] | 0.0 | **0.0** [0.0–0.0] |
| Qwen3.5-4B RUN 4 | 300 | 95.7 [93.0–98.0] | 4.0 | **0.3** [0.0–1.0] |
| NOISY: Qwen3.5-4B RUN 4 | 300 | 71.0 [65.7–75.7] | 28.3 | **0.7** [0.0–1.7] |
| PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 4 | 173 | 83.8 [78.0–89.0] | 14.5 | **1.7** [0.0–4.0] |
| FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 4 | 173 | 85.0 [79.8–90.2] | 11.6 | **3.5** [1.2–6.4] |
| PDF: Qwen3.5-4B RUN 4 | 120 | 97.5 [94.2–100.0] | 2.5 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B RUN 4 | 10 | 80.0 [50.0–100.0] | 20.0 | **0.0** [0.0–0.0] |
| Qwen3.5-4B RUN 5 | 300 | 95.7 [93.3–97.7] | 4.3 | **0.0** [0.0–0.0] |
| NOISY: Qwen3.5-4B RUN 5 | 300 | 72.0 [66.7–76.7] | 27.7 | **0.3** [0.0–1.0] |
| PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 5 | 173 | 83.8 [78.0–89.0] | 14.5 | **1.7** [0.0–4.0] |
| FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 5 | 173 | 85.0 [79.8–90.2] | 11.6 | **3.5** [1.2–6.4] |
| PDF: Qwen3.5-4B RUN 5 | 120 | 96.7 [93.3–99.2] | 3.3 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B RUN 5 | 10 | 80.0 [50.0–100.0] | 20.0 | **0.0** [0.0–0.0] |
| Qwen3.5-4B RUN 6 | 300 | 92.0 [89.0–95.0] | 5.0 | **3.0** [1.3–5.0] |
| NOISY: Qwen3.5-4B RUN 6 | 300 | 68.0 [62.7–73.0] | 29.3 | **2.7** [1.0–4.7] |
| PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 6 | 173 | 81.5 [75.7–87.3] | 12.1 | **6.4** [2.9–9.8] |
| FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 6 | 173 | 84.4 [79.2–89.6] | 9.2 | **6.4** [2.9–10.4] |
| PDF: Qwen3.5-4B RUN 6 | 120 | 88.3 [82.5–94.2] | 2.5 | **9.2** [4.2–15.0] |
| CHALLENGE: Qwen3.5-4B RUN 6 | 10 | 90.0 [70.0–100.0] | 10.0 | **0.0** [0.0–0.0] |

Per style (correct / asked / wrong %):

- Gemma-4-31B end-to-end (base): bill (n=42): 24/0/76; hindi (n=21): 67/0/33; hinglish (n=23): 61/0/39; prescription (n=14): 57/0/43
- Gemma-4-31B reader + engine (base): bill (n=42): 90/10/0; hindi (n=21): 95/5/0; hinglish (n=23): 100/0/0; prescription (n=14): 100/0/0
- Qwen3.5-4B reader + engine (base, zero-shot): bill (n=120): 86/8/6; hindi (n=55): 82/16/2; hinglish (n=72): 79/12/8; prescription (n=53): 79/11/9
- Qwen3.5-4B reader + engine (base, 4-shot prompt): bill (n=120): 71/28/1; hindi (n=55): 49/31/20; hinglish (n=72): 74/15/11; prescription (n=53): 94/6/0
- Qwen3.5-4B reader + engine (FINE-TUNED): bill (n=120): 99/1/0; hindi (n=55): 96/4/0; hinglish (n=72): 96/4/0; prescription (n=53): 100/0/0
- NOISY: Qwen3.5-4B base zero-shot: bill (n=120): 63/27/10; hindi (n=55): 66/34/0; hinglish (n=72): 57/31/12; prescription (n=53): 60/34/6
- NOISY: Qwen3.5-4B FINE-TUNED: bill (n=120): 78/22/0; hindi (n=55): 74/26/0; hinglish (n=72): 78/22/0; prescription (n=53): 76/24/0
- Qwen3.5-4B reader + engine (RUN 3, docs-trained): bill (n=120): 98/2/0; hindi (n=55): 96/4/0; hinglish (n=72): 96/4/0; prescription (n=53): 100/0/0
- NOISY: Qwen3.5-4B RUN 3: bill (n=120): 75/25/0; hindi (n=55): 71/27/2; hinglish (n=72): 72/28/0; prescription (n=53): 72/28/0
- PHOTO->OCR: Qwen3.5-4B base zero-shot: bill (n=120): 69/21/10; prescription (n=53): 36/23/42
- PHOTO->OCR: Qwen3.5-4B run 2: bill (n=120): 75/22/3; prescription (n=53): 42/28/30
- PHOTO->OCR: Qwen3.5-4B RUN 3: bill (n=120): 85/12/2; prescription (n=53): 68/26/6
- FRESH PHOTO (untouched): Qwen3.5-4B base zero-shot: bill (n=120): 68/22/11; prescription (n=53): 30/36/34
- FRESH PHOTO (untouched): Qwen3.5-4B run 2: bill (n=120): 76/20/4; prescription (n=53): 47/26/26
- FRESH PHOTO (untouched): Qwen3.5-4B RUN 3: bill (n=120): 87/12/2; prescription (n=53): 66/24/9
- PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3: bill (n=120): 88/12/0; prescription (n=53): 79/19/2
- FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 3: bill (n=120): 88/10/2; prescription (n=53): 81/11/8
- PDF: Qwen3.5-4B base zero-shot: bill (n=120): 83/8/8
- PDF: Qwen3.5-4B run 2: bill (n=120): 99/1/0
- PDF: Qwen3.5-4B RUN 3: bill (n=120): 98/2/0
- CHALLENGE: Qwen3.5-4B RUN 3: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- CHALLENGE: Gemma-4-31B end-to-end (base): antibiotic-bill (n=1): 0/0/100; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 0/0/100; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/0/100; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- CHALLENGE: Qwen3.5-4B base zero-shot: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 0/100/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 0/100/0
- CHALLENGE: Qwen3.5-4B FINE-TUNED: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- Qwen3.5-4B RUN 4: bill (n=120): 96/4/0; hindi (n=55): 94/4/2; hinglish (n=72): 96/4/0; prescription (n=53): 96/4/0
- NOISY: Qwen3.5-4B RUN 4: bill (n=120): 71/29/0; hindi (n=55): 71/26/4; hinglish (n=72): 75/25/0; prescription (n=53): 66/34/0
- PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 4: bill (n=120): 87/12/1; prescription (n=53): 77/19/4
- FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 4: bill (n=120): 86/12/2; prescription (n=53): 83/9/8
- PDF: Qwen3.5-4B RUN 4: bill (n=120): 98/2/0
- CHALLENGE: Qwen3.5-4B RUN 4: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/100/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- Qwen3.5-4B RUN 5: bill (n=120): 97/3/0; hindi (n=55): 93/7/0; hinglish (n=72): 93/7/0; prescription (n=53): 100/0/0
- NOISY: Qwen3.5-4B RUN 5: bill (n=120): 73/27/0; hindi (n=55): 71/27/2; hinglish (n=72): 71/29/0; prescription (n=53): 72/28/0
- PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 5: bill (n=120): 87/12/2; prescription (n=53): 77/21/2
- FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 5: bill (n=120): 88/11/2; prescription (n=53): 79/13/8
- PDF: Qwen3.5-4B RUN 5: bill (n=120): 97/3/0
- CHALLENGE: Qwen3.5-4B RUN 5: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/100/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- Qwen3.5-4B RUN 6: bill (n=120): 91/2/7; hindi (n=55): 91/7/2; hinglish (n=72): 92/8/0; prescription (n=53): 96/4/0
- NOISY: Qwen3.5-4B RUN 6: bill (n=120): 64/31/5; hindi (n=55): 71/26/4; hinglish (n=72): 72/28/0; prescription (n=53): 68/32/0
- PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 6: bill (n=120): 83/10/7; prescription (n=53): 77/17/6
- FRESH PHOTO, PP-OCRv5 OCR: Qwen3.5-4B RUN 6: bill (n=120): 86/8/6; prescription (n=53): 81/11/8
- PDF: Qwen3.5-4B RUN 6: bill (n=120): 88/2/9
- CHALLENGE: Qwen3.5-4B RUN 6: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/100/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
