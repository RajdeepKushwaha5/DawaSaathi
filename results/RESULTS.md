| System | n | Correct % [95% CI] | Asked user % | **Confidently wrong %** [95% CI] |
|---|---|---|---|---|
| Gemma-4-31B end-to-end (base) | 100 | 46.0 [36.0–56.0] | 0.0 | **54.0** [44.0–64.0] |
| Gemma-4-31B reader + engine (base) | 100 | 95.0 [90.0–99.0] | 5.0 | **0.0** [0.0–0.0] |
| Qwen3.5-4B reader + engine (base, zero-shot) | 300 | 77.3 [72.7–82.3] | 11.0 | **11.7** [8.3–15.3] |
| Qwen3.5-4B reader + engine (base, 4-shot prompt) | 300 | 69.3 [64.3–74.7] | 19.7 | **11.0** [7.7–14.3] |
| Qwen3.5-4B reader + engine (FINE-TUNED) | 300 | 98.3 [96.7–99.7] | 1.7 | **0.0** [0.0–0.0] |
| NOISY: Qwen3.5-4B base zero-shot | 300 | 50.7 [45.3–56.3] | 35.7 | **13.7** [10.0–17.3] |
| NOISY: Qwen3.5-4B FINE-TUNED | 300 | 63.3 [57.7–68.7] | 32.0 | **4.7** [2.3–7.0] |
| CHALLENGE: Gemma-4-31B end-to-end (base) | 10 | 70.0 [40.0–100.0] | 0.0 | **30.0** [0.0–60.0] |
| CHALLENGE: Qwen3.5-4B base zero-shot | 10 | 70.0 [40.0–100.0] | 30.0 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B FINE-TUNED | 10 | 100.0 [100.0–100.0] | 0.0 | **0.0** [0.0–0.0] |

Per style (correct / asked / wrong %):

- Gemma-4-31B end-to-end (base): bill (n=42): 24/0/76; hindi (n=21): 67/0/33; hinglish (n=23): 61/0/39; prescription (n=14): 57/0/43
- Gemma-4-31B reader + engine (base): bill (n=42): 90/10/0; hindi (n=21): 95/5/0; hinglish (n=23): 100/0/0; prescription (n=14): 100/0/0
- Qwen3.5-4B reader + engine (base, zero-shot): bill (n=120): 86/8/6; hindi (n=55): 82/16/2; hinglish (n=72): 81/11/8; prescription (n=53): 49/11/40
- Qwen3.5-4B reader + engine (base, 4-shot prompt): bill (n=120): 71/28/1; hindi (n=55): 53/24/24; hinglish (n=72): 76/12/11; prescription (n=53): 74/6/21
- Qwen3.5-4B reader + engine (FINE-TUNED): bill (n=120): 99/1/0; hindi (n=55): 96/4/0; hinglish (n=72): 97/3/0; prescription (n=53): 100/0/0
- NOISY: Qwen3.5-4B base zero-shot: bill (n=120): 58/30/12; hindi (n=55): 58/38/4; hinglish (n=72): 43/38/19; prescription (n=53): 36/43/21
- NOISY: Qwen3.5-4B FINE-TUNED: bill (n=120): 68/29/2; hindi (n=55): 66/31/4; hinglish (n=72): 56/33/11; prescription (n=53): 60/38/2
- CHALLENGE: Gemma-4-31B end-to-end (base): antibiotic-bill (n=1): 0/0/100; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 0/0/100; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/0/100; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- CHALLENGE: Qwen3.5-4B base zero-shot: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 0/100/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 0/100/0
- CHALLENGE: Qwen3.5-4B FINE-TUNED: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
