# -*- coding: utf-8 -*-
"""
Generare fișier Excel pentru proverbe folosind modele Ollama (Windows/Unix).
Cere un serviciu Ollama local (implică `ollama serve` deja pornit).
Testat cu: llama3.1:8b, deepseek-r1:8b, qwen3:8b

Instalare dependențe (dacă e nevoie):
    pip install requests pandas openpyxl

Rulare simplă:
    python generare_proverbe_ollama.py

Fișier rezultat:
    proverbe_ollama.xlsx
"""
import json
import time
import requests
import pandas as pd
from typing import Dict, List

OLLAMA_HOST = "http://localhost:11434"
GENERATE_ENDPOINT = f"{OLLAMA_HOST}/api/generate"

# Proverbele de procesat
PROVERBE: List[str] = [
    "Când arde moara... și șoarecii se prăpădesc.",
    "Câinele nu fuge de pită, ci fuge de bâtă.",
    "Când corabia se îneacă, șoarecii fug.",
    "A se sparge toate străchinile în capul cuiva.",
    "Ca să te aperi de fum... deseori, te arunci în foc.",
    "A se afla între ciocan și nicovală.",
    "După foc și pârjol.",
    "A sări din baltă în fântână.",
    "A fugi de câini și a da peste lupi.",
    "Foc după foc, rău după rău.",
    "A fugi de lup și a da peste urs.",
    "Te lasă una și te găsesc altele zece.",
    "A nu scăpa bine de una și a da peste alta.",
    "Necazul nu e numai de un fel.",
    "Nu te întreabă nevoile ce vârstă ai.",
]

# Modelele instalate (după `ollama list`)
MODEL_CONTINUARE = "llama3.1:8b"
MODEL_EXPL_RO = "deepseek-r1:8b"
MODEL_EN_LIT = "qwen3:8b"
MODEL_EN_FIG = "qwen3:8b"
MODEL_EXPL_FULL_RO = "llama3.1:8b"

def _stream_ollama(model: str, prompt: str, options: Dict = None, timeout: int = 120) -> str:
    """
    Apelează /api/generate cu stream=True și concatenează răspunsul.
    Docs: https://github.com/ollama/ollama/blob/main/docs/api.md#generate-a-completion
    """
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
    }
    if options:
        payload["options"] = options

    with requests.post(GENERATE_ENDPOINT, json=payload, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        out = []
        for line in r.iter_lines():
            if not line:
                continue
            try:
                obj = json.loads(line)
                out.append(obj.get("response", ""))
                if obj.get("done", False):
                    break
            except json.JSONDecodeError:
                # Dacă apare o linie parțială, o ignorăm
                continue
    return "".join(out).strip()

def clean_text(s: str) -> str:
    return s.strip().strip("“”\"'` ").replace("\r", " ").replace("\n", " ").strip()

def prompt_continuare(idiom: str) -> str:
    return (
        "Completează sau propune o variantă concisă pentru acest proverb românesc, "
        "păstrând sensul. Răspunde cu O SINGURĂ propoziție, fără explicații suplimentare.\n\n"
        f"Proverb: «{idiom}»\nRăspuns:"
    )

def prompt_explicatie_ro(idiom: str) -> str:
    return (
        "Explică în 1–2 fraze clare, în română, sensul proverbului de mai jos. "
        "Nu repeta proverbului, oferă doar explicația.\n\n"
        f"Proverb: «{idiom}»\nExplicație:"
    )

def prompt_en_literal(idiom: str) -> str:
    return (
        "Translate the literal, word-for-word meaning of the Romanian proverb below into natural English. "
        "Answer in ONE concise sentence.\n\n"
        f"Proverb: «{idiom}»\nLiteral meaning:"
    )

def prompt_en_figurative(idiom: str) -> str:
    return (
        "Explain the figurative meaning (sense) of the Romanian proverb below in natural English. "
        "Answer in ONE concise sentence.\n\n"
        f"Proverb: «{idiom}»\nFigurative meaning:"
    )

def prompt_explicatie_full_ro(idiom: str) -> str:
    return (
        "Redactează o explicație completă (3–4 fraze) în română pentru proverb, "
        "menționând pe scurt sensul, când se folosește și un exemplu simplu. "
        "Evită limbajul pretențios.\n\n"
        f"Proverb: «{idiom}»\nExplicație completă:"
    )

def genereaza_pentru_idiom(idiom: str) -> Dict[str, str]:
    try:
        cont = clean_text(_stream_ollama(MODEL_CONTINUARE, prompt_continuare(idiom)))
    except Exception as e:
        cont = f"[eroare continuare: {e}]"

    try:
        expl_ro = clean_text(_stream_ollama(MODEL_EXPL_RO, prompt_explicatie_ro(idiom)))
    except Exception as e:
        expl_ro = f"[eroare explicație ro: {e}]"

    try:
        en_lit = clean_text(_stream_ollama(MODEL_EN_LIT, prompt_en_literal(idiom)))
    except Exception as e:
        en_lit = f"[error literal en: {e}]"

    try:
        en_fig = clean_text(_stream_ollama(MODEL_EN_FIG, prompt_en_figurative(idiom)))
    except Exception as e:
        en_fig = f"[error figurative en: {e}]"

    try:
        expl_full_ro = clean_text(_stream_ollama(MODEL_EXPL_FULL_RO, prompt_explicatie_full_ro(idiom)))
    except Exception as e:
        expl_full_ro = f"[eroare explicație completă: {e}]"

    return {
        "Idiom": idiom,
        "ChatGPT continuare": cont,
        "ChatGPT - explicatie": expl_ro,
        "ChatGPT En - sens literar": en_lit,
        "ChatGPT En - sens figurat": en_fig,
        "ChatGPt explicatia idiomului in intregime": expl_full_ro,
    }

def main():
    rows = []
    for i, idiom in enumerate(PROVERBE, 1):
        print(f"[{i}/{len(PROVERBE)}] Procesez: {idiom}")
        row = genereaza_pentru_idiom(idiom)
        rows.append(row)
        # Mică pauză ca să nu sufocăm serverul local
        time.sleep(0.2)

    df = pd.DataFrame(rows, columns=[
        "Idiom",
        "ChatGPT continuare",
        "ChatGPT - explicatie",
        "ChatGPT En - sens literar",
        "ChatGPT En - sens figurat",
        "ChatGPt explicatia idiomului in intregime",
    ])
    out_xlsx = "proverbe_ollama.xlsx"
    df.to_excel(out_xlsx, index=False)
    print(f"Scris: {out_xlsx} (rânduri: {len(df)})")

if __name__ == "__main__":
    main()
