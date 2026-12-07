"""DawaSaathi demo: photo, PDF or text of a medicine bill -> Hindi check card.

    upload / text -> OCR (RapidOCR, PDFs read from their text layer)
                  -> fine-tuned Qwen3.5-4B reader (JSON facts only, llama.cpp on CPU)
                  -> code checks every reading against the text, asks when unsure
                  -> rules engine: exact Jan Aushadhi generic, saving, NPPA overcharge
                  -> fixed Hindi template
The user sees and can correct every fact the model read; the card is recomputed by code.
Nothing is stored: the bill never leaves this Space.
"""

from __future__ import annotations

import json
from pathlib import Path

import gradio as gr

import reader
from dawasaathi.ask_i18n import ask
from dawasaathi.card_i18n import NAMES, REVIEWED, answer_in
from dawasaathi.engine import load_catalog
from dawasaathi.ocr import file_text
from dawasaathi.pipeline import ExtractionError, Result, parse_extraction, run, to_line

HERE = Path(__file__).parent
HEADERS = ["brand", "pack_size", "strips", "units", "amount", "doses_per_day"]
EXAMPLE_TEXTS = [
    "bhaiya mummy ki dawai hai telma chalis subah ek aur raat ko rosuvas das, dono ka patta 15 goli wala, "
    "telma ka 123 aur rosuvas ka 292 rupay lagta hai",
    "पापा रोज़ सुबह-शाम ग्लाइकोमेट 500 SR खाते हैं, 20 गोली का पत्ता 47 रुपये 71 पैसे का आता है",
    "Rx\nTab Augmentin 625 Duo 1-1-1 x 5 days\nTab Dolo 650 TDS x 3 days",
    "MEDICAL STORE\nTELMA 40 TAB  15  450.00\nNET 450.00",
]


def table(items: list[dict]) -> list[list]:
    return [[i.get(k) for k in HEADERS] for i in items]


def cell(key: str, value):
    """One edited table cell -> the JSON value the pipeline expects (blank -> null)."""
    if value is None or str(value).strip() in ("", "None", "nan"):
        return None
    return float(value) if key == "amount" else int(float(value))


def items_from(rows) -> list[dict]:
    values = rows.values.tolist() if hasattr(rows, "values") else rows
    return [{"brand": str(row[0]).strip(), **{k: cell(k, v) for k, v in zip(HEADERS[1:], row[1:])}}
            for row in values if str(row[0] or "").strip() not in ("", "None", "nan")]


def explain_match(fact, line) -> list[str]:
    b, v = fact.brand, line.verdict
    source = "from your bill" if line.price_source == "paid" else "catalogue price"
    rows = [f"- matched catalogue brand: {b.name} · listed ₹{b.price_per_unit:.2f} per unit",
            f"- price used: ₹{line.paid_per_unit:.2f} per unit ({source})",
            f"- doses per day: {line.units_per_day}{'' if fact.dose_stated else ' (assumed, not stated)'}"]
    if v.generic is not None:
        rows.append(f"- Jan Aushadhi exact match: {v.generic.name} (code {v.generic.drug_code}) "
                    f"₹{v.generic.price_per_unit:.2f} per unit")
    if v.savings:
        rows.append(f"- monthly saving = (your price − generic price) × doses × 30 = ₹{v.savings['monthly_saving']:.2f}")
    if v.max_legal_per_unit:
        state = "OVERCHARGED" if v.overcharged else "within the legal price"
        rows.append(f"- NPPA ceiling + GST: ₹{v.max_legal_per_unit:.2f} per unit → {state}")
    return rows


def why(result: Result) -> str:
    """Plain account of every number on the card: where it came from and how it was computed."""
    catalog = load_catalog()
    parts = []
    for fact in result.facts:
        if fact.brand is None:
            body = ["- not in the brand catalogue (PMBI / market data), so nothing is claimed about it"]
        else:
            body = explain_match(fact, to_line(fact, catalog))
        sure = min(fact.brand_confidence, fact.price_confidence) >= 1
        parts.append("\n".join([f"**{fact.brand_text}**", *body,
                                f"- confidence: {'sure' if sure else 'needs your confirmation'}"]))
    return "\n\n".join(parts) or "No medicine read."


LANGUAGES = [(name if code in REVIEWED else f"{name} (machine-translated)", code) for code, name in NAMES.items()]


def card_text(result: Result, lang: str) -> str:
    """Same facts, same numbers: only the fixed sentences around them change with the language."""
    if lang == "hi" or not result.facts:
        return result.text
    catalog = load_catalog()
    return answer_in([to_line(f, catalog) for f in result.facts], lang)


def render(result: Result, lang: str = "hi") -> tuple[str, str]:
    card = f"```\n{card_text(result, lang)}\n```"         # the template already ends with the safety line
    header = ask(lang)["header"]
    questions = "" if result.certain else f"### 🙋 {header}\n" + "\n".join(f"- {q}" for q in result.confirmations)
    return card, questions


def check(upload, text: str, lang: str = "hi"):
    source = file_text(upload) if upload else ""
    source = "\n".join(x for x in (source, (text or "").strip()) if x)
    if not source:
        return "बिल या पर्चे की फ़ोटो/PDF डालें, या दवा लिखें।", "", [], "", "", ""
    raw, seconds = reader.read(source)
    try:
        items = parse_extraction(raw)
    except ExtractionError:
        items = []
    result = run(items, source=source, lang=lang) if items else run([], lang=lang)
    card, questions = render(result, lang)
    details = f"{why(result)}\n\n---\n**Text the reader saw** ({'photo/PDF → OCR' if upload else 'typed'}):\n```\n{source}\n```\n" \
              f"**Model output** ({seconds:.1f}s on CPU):\n```json\n{raw.strip()}\n```"
    return card, questions, table(items), details, source, json.dumps(items, ensure_ascii=False)


def relabel(items_json: str, source: str, lang: str):
    """Language changed: the same facts and checks, re-rendered without a new model call."""
    items = json.loads(items_json) if items_json else []
    if not items:
        return gr.update(), gr.update()
    return render(run(items, source=source or None, lang=lang), lang)


def recompute(rows, source: str, lang: str = "hi"):
    """The user corrected the facts: code recomputes the card. Their edits are taken as stated."""
    items = items_from(rows)
    result = run(items, lang=lang)
    card, questions = render(result, lang)
    return card, questions, why(result)


EXAMPLE_FILES = sorted(str(p) for p in (HERE / "examples").glob("*.jpg"))

with gr.Blocks(title="DawaSaathi · दवा साथी") as demo:
    gr.Markdown("# दवा साथी · DawaSaathi\n**बिल या पर्चे की फ़ोटो डालें — हम बताएँगे कि जन औषधि में बिल्कुल यही दवा कितने में मिलती है, "
                "और कहीं आपसे कानूनी सीमा से ज़्यादा पैसे तो नहीं लिए गए।**  \n"
                "Upload a medicine bill or prescription (photo or PDF) or type it in Hindi, Hinglish or English.")
    source_state, items_state = gr.State(""), gr.State("")
    with gr.Row():
        with gr.Column(scale=1):
            upload = gr.File(label="बिल / पर्चा (photo or PDF)", file_types=["image", ".pdf"], type="filepath")
            text = gr.Textbox(label="या यहाँ लिखें / or type", lines=4,
                              placeholder="e.g. Telma 40 subah ek, patta 15 goli ka 123 rupay")
            lang = gr.Dropdown(LANGUAGES, value="hi", label="कार्ड की भाषा · Card language")
            go = gr.Button("जाँचें · Check", variant="primary")
            gr.Markdown("The reader runs on this Space's free CPU: a new bill takes about a minute. "
                        "The examples below are pre-computed and open instantly.")
        with gr.Column(scale=1):
            card = gr.Markdown()
            questions = gr.Markdown()
            facts = gr.Dataframe(headers=HEADERS, label="What the model read — edit anything wrong, then recompute",
                                 interactive=True, column_count=len(HEADERS))
            again = gr.Button("मेरे सुधार से दोबारा जाँचें · Recompute with my corrections")
            with gr.Accordion("Why this answer? (every number explained)", open=False):
                details = gr.Markdown()
    gr.Markdown("Sources: Jan Aushadhi product list (PMBI) and NPPA ceiling prices. Model: "
                "[dawasaathi-reader-4b](https://huggingface.co/rajdeepsingh67/dawasaathi-reader-4b). "
                "The model only *reads*; every price, saving and overcharge is computed by code. "
                "Your bill is processed in this Space and not stored.")
    outputs = [card, questions, facts, details, source_state, items_state]
    gr.Examples([[None, t] for t in EXAMPLE_TEXTS] + [[f, ""] for f in EXAMPLE_FILES], inputs=[upload, text],
                outputs=outputs, fn=check, cache_examples=True,
                label="Examples: voice notes, a prescription, an overcharged bill, and held-out bill photos")
    go.click(check, [upload, text, lang], outputs)
    again.click(recompute, [facts, source_state, lang], [card, questions, details])
    lang.change(relabel, [items_state, source_state, lang], [card, questions])

if __name__ == "__main__":
    reader.start()
    reader.read("Telma 40")        # warm-up: the fixed instruction prefix is now cached for every request
    demo.queue(max_size=16).launch(theme=gr.themes.Soft())
