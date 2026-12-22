#!/usr/bin/env python3
"""Génère pitch + lettre de motivation par offre (top N) via LM Studio local."""
import json, urllib.request, time, sys, os

SRC = os.environ.get("JOBS_JSON", os.path.expanduser("~/.hermes/cache/scratch/fw_jobs_scored.json"))
OUT = os.environ.get("LETTERS_JSON", os.path.expanduser("~/.hermes/cache/scratch/letters.json"))
TOP_N = int(os.environ.get("TOP_N", "32"))
MIN_SCORE = float(os.environ.get("MIN_SCORE", "10"))
MODEL = os.environ.get("GL_MODEL", "deepseek-flash")
API = "https://api.deepseek.com/v1/chat/completions"

def _api_key():
    k = os.environ.get("DEEPSEEK_API_KEY")
    if k: return k
    env = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env):
        for ln in open(env):
            if ln.startswith("DEEPSEEK_API_KEY=") and "=" in ln:
                return ln.split("=",1)[1].strip().strip('"').strip("'")
    raise SystemExit("DEEPSEEK_API_KEY introuvable")

PROFILE = (
"Thasin Jahangir — Ingénieur QA Senior, freelance SASU ATMAN (facturation directe, ou sous-traitance via ESN). "
"15 ans de tests et recette logiciels (20 ans en IT). Spécialités : recette fonctionnelle (UAT), tests de non-régression, "
"stratégie et plan de test, conception de cas de test (techniques ISTQB), gestion des anomalies, bilans de recette et Go/NoGo fondés sur des preuves. "
"Références : BRED Banque Populaire 2023-2026 (projet ARGOS, nouvel outil B2B de facturation électronique et conformité réglementaire — "
"Jira, Xray, SQL, mainframe, Corcentric, ServiceNow) ; Accor 2016-2021 (Mobile QA Lead, applications iOS/Android déployées dans 100+ pays, "
"Jira, Xray, Dynatrace, BrowserStack) ; Oodrive 2011-2016 (cloud souverain B2B/B2C) ; Vinci Construction (SAP BPC/HANA, consolidation financière) ; "
"Visiodent (santé). Outils : Jira, Xray, Zephyr, TestRail, Postman (API REST/SOAP), SQL, Charles Proxy, Crashlytics. "
"Automatisation : Playwright TypeScript, Appium, Ranorex, CI GitLab/GitHub Actions, Docker, Python. "
"Test assisté par IA (LLMs locaux, prompt engineering). Méthodes : Agile Scrum, 3 Amigos, BDD/Gherkin, shift-left. "
"Paris / Île-de-France, remote ou hybride. Contact : thasin@live.com, 07 69 78 72 13."
)

PROMPT = """Tu écris pour Thasin (profil ci-dessous) une réponse courte à une mission freelance.

PROFIL :
{profile}

OFFRE ({title} — {company}, {location}, publiée {date}):
{desc}

Règles absolues :
- Français naturel, phrases courtes, zéro superlatif, zéro langue de bois, zéro emoji.
- La lettre fait 90 à 140 mots, 3 ou 4 paragraphes courts. Elle relie AU MOINS DEUX exigences précises de l'offre à une expérience réelle et nommée du profil (client, outil, contexte). Si l'offre n'est pas compatible avec le profil, dis-le sans détour dans "raison" et écris quand même la lettre la plus honnête possible.
- "pitch" : 2 phrases maximum à mettre en tête du message de candidature (l'accroche).
- "raison" : 1 phrase — pourquoi ça matche (ou le risque principal).
- Commence la lettre par "Bonjour," et termine par une ligne de disponibilité + contact.
- Termine la lettre par "\n\nCordialement,\nThasin Jahangir".

Réponds UNIQUEMENT avec un JSON valide :
{{"pitch": "...", "lettre": "...", "raison": "..."}}"""

def call(prompt, tries=3):
    body = json.dumps({
        "model": MODEL, "temperature": 0.4, "max_tokens": 1000, "thinking": {"type": "disabled"},
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(API, data=body, headers={
                "Content-Type": "application/json", "Authorization": "Bearer " + _api_key()})
            with urllib.request.urlopen(req, timeout=180) as r:
                j = json.loads(r.read())
            txt = j["choices"][0]["message"]["content"]
            start, end = txt.find("{"), txt.rfind("}")
            if start < 0 or end < 0:
                raise ValueError("pas de JSON dans la réponse")
            return json.loads(txt[start:end+1])
        except Exception as e:
            print(f"  retry {i+1}: {e}", flush=True)
            time.sleep(3)
    return None

def main():
    import threading
    from concurrent.futures import ThreadPoolExecutor
    jobs = json.load(open(SRC))
    todo = [j for j in jobs if j["score"] >= MIN_SCORE][:TOP_N]
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    lock = threading.Lock()
    done = [0]
    def work(j):
        if j["url"] in out and out[j["url"]].get("lettre"):
            return
        p = PROMPT.format(profile=PROFILE, title=j["title"], company=j["company"],
                          location=j.get("location",""), date=j.get("date_posted","")[:10],
                          desc=j["description"][:1800])
        r = call(p)
        if r:
            with lock:
                out[j["url"]] = r
                json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
        with lock:
            done[0] += 1
            print(f"[{done[0]}/{len(todo)}] {j['title'][:60]} -> {'ok' if r else 'FAIL'}", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(work, todo))
    print("DONE", len(out), "lettres")

if __name__ == "__main__":
    main()
