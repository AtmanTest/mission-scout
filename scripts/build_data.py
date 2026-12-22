#!/usr/bin/env python3
"""Construit data.js à partir de fw_jobs_scored.json + letters.json (pitch/lettre IA)."""
import json, os, datetime

CACHE = os.path.expanduser("~/.hermes/cache/scratch")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

jobs = json.load(open(os.path.join(CACHE, "fw_jobs_scored.json")))
try:
    letters = json.load(open(os.path.join(CACHE, "letters.json")))
except Exception:
    letters = {}

PROFILE = "Thasin Jahangir · Ingénieur QA Senior freelance (SASU ATMAN) · 15 ans tests & recette · BRED · Accor · Oodrive · Paris / IDF / Remote"
out = []
for j in jobs:
    d = {k: j.get(k) for k in ["url","title","company","date_posted","location","employment","description","score","age_days","keywords","source","tjm"]}
    try:
        d["epoch"] = int(datetime.datetime.fromisoformat(j["date_posted"][:10]).timestamp() * 1000)
    except Exception:
        d["epoch"] = None
    l = letters.get(j["url"]) or {}
    d["pitch"] = l.get("pitch"); d["lettre"] = l.get("lettre"); d["raison"] = l.get("raison")
    out.append(d)

payload = {"generated_at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
           "profile": PROFILE, "jobs": out}
with open(os.path.join(ROOT, "data.js"), "w") as f:
    f.write("window.DATA = ")
    json.dump(payload, f, ensure_ascii=False)
    f.write(";\n")
with_letters = sum(1 for d in out if d.get("lettre"))
print(f"data.js écrit : {len(out)} offres, {with_letters} avec lettre IA")
