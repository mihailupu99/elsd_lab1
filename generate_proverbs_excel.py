import requests
import pandas as pd
import os
import json

# ===========================
# CONFIGURARE
# ===========================
proverbe = [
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
    "Nu te întreabă nevoile ce vârstă ai."
]

MODELE = ["llama3.1:8b", "deepseek-r1:8b", "qwen3:8b"]
OUTPUT_FOLDER = "responses"
EXCEL_FILE = "proverbe_llm.xlsx"

# ===========================
# FUNCȚII
# ===========================


def query_ollama(prompt, model):
    """Trimite promptul la Ollama și returnează textul generat."""
    url = "http://localhost:11434/api/generate"
    response = requests.post(url, json={"model": model, "prompt": prompt})
    text = ""
    for line in response.iter_lines():
        if line:
            data = line.decode("utf-8")
            if '"response"' in data:
                text += data.split('"response":"')[1].split('"')[
                    0].replace('\\n', '\n')
    return text.strip()


def genereaza_prompt(proverb):
    return f"""
Analizează proverbul românesc: "{proverb}".

1️⃣ Creează o continuare firească în stilul proverbelor populare.
2️⃣ Explică sensul său în română.
3️⃣ Tradu-l literal în engleză.
4️⃣ Oferă sensul figurat în engleză (echivalent idiomatic).
5️⃣ Redă o explicație completă, clară, a idiomului, pe scurt.
Răspunde STRICT în format JSON cu cheile:
{{"continuare": "...", "explicatie_ro": "...", "literal_en": "...", "figurativ_en": "...", "explicatie_finala": "..."}}
"""


def proceseaza_proverb(model, proverb, index):
    prompt = genereaza_prompt(proverb)
    print(f"🔹 [{model}] Proverb {index+1}/{len(proverbe)}: {proverb}")

    try:
        rezultat = query_ollama(prompt, model)
        data = {}

        # 🧩 1. Încercăm să parsăm direct ca JSON valid
        try:
            data = json.loads(rezultat)
        except json.JSONDecodeError:
            # 🧹 2. Curățăm textul — eliminăm ```json ... ```
            cleaned = rezultat.strip()
            cleaned = cleaned.replace("```json", "").replace("```", "").strip()

            # 🧩 3. Unele modele pun \ în loc de " — le reparăm
            cleaned = cleaned.replace("\\", "\"")

            # 🧩 4. Încercăm din nou să parsăm
            try:
                data = json.loads(cleaned)
            except Exception:
                # 🧩 5. Ultim fallback: punem tot textul în explicatie_finala
                data = {
                    "continuare": "",
                    "explicatie_ro": "",
                    "literal_en": "",
                    "figurativ_en": "",
                    "explicatie_finala": rezultat
                }

        # 🟩 Curățăm numele modelului pentru sistemul de fișiere Windows
        safe_model_name = model.replace(":", "_").replace("/", "_")

        # Creează directoare dacă lipsesc
        os.makedirs(f"{OUTPUT_FOLDER}/{safe_model_name}", exist_ok=True)

        # Salvează răspunsul complet JSON
        file_path = f"{OUTPUT_FOLDER}/{safe_model_name}/proverb_{index+1}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Returnează pentru Excel
        return {
            f"{model} continuare": data.get("continuare", "").strip(),
            f"{model} explicatie_ro": data.get("explicatie_ro", "").strip(),
            f"{model} literal_en": data.get("literal_en", "").strip(),
            f"{model} figurativ_en": data.get("figurativ_en", "").strip(),
            f"{model} explicatie_finala": data.get("explicatie_finala", "").strip()
        }

    except Exception as e:
        print("❌ Eroare:", e)
        return None


# ===========================
# EXECUȚIE
# ===========================
rows = []

for i, proverb in enumerate(proverbe):
    row = {"Idiom": proverb}
    for model in MODELE:
        rezultat = proceseaza_proverb(model, proverb, i)
        if rezultat:
            row.update(rezultat)
    rows.append(row)

# Salvăm în Excel
df = pd.DataFrame(rows)
df.to_excel(EXCEL_FILE, index=False)
print(f"\n✅ Fișier Excel generat: {EXCEL_FILE}")
print(f"📁 JSON-urile brute sunt salvate în folderul: {OUTPUT_FOLDER}/")
