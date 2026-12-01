| System | n | Correct % [95% CI] | Asked user % | **Confidently wrong %** [95% CI] |
|---|---|---|---|---|
| Gemma-4-31B end-to-end (base) | 100 | 46.0 [36.0–56.0] | 0.0 | **54.0** [44.0–64.0] |
| Gemma-4-31B reader + engine (base) | 100 | 95.0 [90.0–99.0] | 5.0 | **0.0** [0.0–0.0] |
| CHALLENGE: Gemma-4-31B end-to-end (base) | 10 | 70.0 [40.0–100.0] | 0.0 | **30.0** [0.0–60.0] |
| CHALLENGE: Qwen3.5-4B base zero-shot | 10 | 70.0 [40.0–100.0] | 30.0 | **0.0** [0.0–0.0] |
| CHALLENGE: Qwen3.5-4B FINE-TUNED | 10 | 100.0 [100.0–100.0] | 0.0 | **0.0** [0.0–0.0] |

Per style (correct / asked / wrong %):

- Gemma-4-31B end-to-end (base): bill (n=42): 24/0/76; hindi (n=21): 67/0/33; hinglish (n=23): 61/0/39; prescription (n=14): 57/0/43
- Gemma-4-31B reader + engine (base): bill (n=42): 90/10/0; hindi (n=21): 95/5/0; hinglish (n=23): 100/0/0; prescription (n=14): 100/0/0
- CHALLENGE: Gemma-4-31B end-to-end (base): antibiotic-bill (n=1): 0/0/100; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 0/0/100; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 0/0/100; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
- CHALLENGE: Qwen3.5-4B base zero-shot: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 0/100/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 0/100/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 0/100/0
- CHALLENGE: Qwen3.5-4B FINE-TUNED: antibiotic-bill (n=1): 100/0/0; bill-gst (n=1): 100/0/0; bill-overcharge (n=1): 100/0/0; pan-ec (n=1): 100/0/0; rx-shorthand (n=1): 100/0/0; rx-tds (n=1): 100/0/0; thyroid (n=1): 100/0/0; unknown-brand (n=1): 100/0/0; voice-devanagari (n=1): 100/0/0; voice-hinglish (n=1): 100/0/0
