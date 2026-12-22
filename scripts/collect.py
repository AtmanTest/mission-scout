#!/usr/bin/env python3
"""Collecte Free-Work : sitemap officiel -> fiches mission -> JSON-LD -> scoring CV.
Sortie : ~/.hermes/cache/scratch/fw_jobs_scored.json
100 % flux publics (robots.txt Free-Work autorise la lecture), aucune automatisation LinkedIn."""
import urllib.request, gzip, re, json, html, os, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

CACHE = os.path.expanduser("~/.hermes/cache/scratch")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/125",
      "Accept-Encoding": "gzip", "Accept-Language": "fr-FR,fr;q=0.9"}

def get(url, timeout=35):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = r.read()
        if d[:2] == b"\x1f\x8b": d = gzip.decompress(d)
        return d.decode("utf-8", "ignore")

SITEMAP = "https://statics.free-work.com/sitemap-job-postings-fr--tech.xml"
KW = ["-test","test-","testeur","testeuse","-qa-","qa-","-qa","quality","qualite","recette","non-regression","tnr","validation"]
BAD  = ["pentest","pen-test","pen test","securite","sécurité","erp","seo","qad","stage","alternance","pepite","hse",
        "qualite-securite-environnement","qse","industrielle","logistique","chantier","electricite","electrotech",
        "genie-civil","d365","dynamics","vente","commercial","conducteur-travaux","cyber","iso","audit-energetique","hbb"]

def strip_tags(h):
    h = re.sub(r'<br\s*/?>|</p>|</li>', '\n', h)
    h = re.sub(r'<[^>]+>', ' ', h)
    return html.unescape(re.sub(r'[ \t]+', ' ', h))

def parse(u):
    try:
        d = get(u)
        for x in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', d, re.S):
            try: j = json.loads(x)
            except Exception: continue
            for it in (j if isinstance(j, list) else [j]):
                if it.get("@type") == "JobPosting":
                    loc = (it.get("jobLocation") or [{}])[0] if isinstance(it.get("jobLocation"), list) else (it.get("jobLocation") or {})
                    addr = loc.get("address") or {}
                    org = it.get("hiringOrganization") or {}
                    if isinstance(org, str): org = {"name": org}
                    return {"url": u,
                            "title": html.unescape(it.get("title","")).strip(),
                            "company": org.get("name",""),
                            "date_posted": it.get("datePosted",""),
                            "location": ", ".join(x for x in [addr.get("addressLocality"), addr.get("addressRegion")] if x),
                            "country": addr.get("addressCountry",""),
                            "employment": it.get("employmentType",""),
                            "description": strip_tags(it.get("description",""))[:3500],
                            "source": "Free-Work"}
    except Exception:
        pass
    return None

POS = {
 "recette":3.2,"uat":3.2,"non-regression":4,"non regression":4,"non-régression":4,"tnr":4,
 "cahier de recette":3.5,"cas de test":3,"plan de test":3,"stratégie de test":3.2,"strategie de test":3.2,
 "go/nogo":3,"anomalie":1.5,"test fonctionnel":2.5,
 "qa engineer":2.5,"qa lead":3,"testeur":2.5,"testeuse":2.5,"ingénieur test":3,"ingenieur test":3,
 "qa":1.2,"test":0.8,"qualité":1,"qualite":1,"quality":1,"validation":0.8,
 "istqb":3,"jira":1.8,"xray":3,"zephyr":3,"testrail":2,"testlink":1.5,"redmine":1,
 "postman":2,"api rest":1.8,"soap":1.5,"sql":1.5,"oracle":1,
 "playwright":4,"selenium":2.8,"cucumber":2.8,"gherkin":2.8,"bdd":2.2,"appium":2.8,"ranorex":2.5,"vitest":2,
 "automatisation des tests":2.8,"tests automatisés":2.2,"test automation":2.5,
 "ios":1.5,"android":1.5,"mobile":1.2,"multilingue":1.5,"multi-devises":2,
 "banque":3.5,"bancaire":3.2,"bred":5,"bforbank":5,"facturation électronique":3.5,"facturation electronique":3.5,
 "facturation":2,"administration fiscale":2.5,"conformité":1.5,"conformite":1.5,"réglementaire":1.5,"reglementaire":1.5,
 "épargne":1.5,"epargne":1.5,"assurance":1,"comptabilité":1.2,"comptabilite":1.2,
 "sap bpc":2,"consolidation":1.5,"scrum":1,"agile":0.8,"3 amigos":2,"shift-left":2.5,
 "freelance":1.5,"mission":0.8}
LOC = {"paris":3,"île-de-france":2.5,"ile-de-france":2.5,"idf":2.5,"remote":2.5,"télétravail":2,"teletravail":2,"full remote":3,"hybride":1.5,"home office":1.5}
NEG = {"pentest":-4,"pen-test":-4,"hack":-2,"cybersécurité":-2.5,"cybersecurite":-2.5,"habilitation":-2,
       "défense":-3,"defense":-3,"secret":-2.5,"nucléaire":-2,"eolien":-2,"chantier":-2,"embarqué":-1.2,"automobile":-1.5}

def score_job(j, today):
    txt = (j["title"] + " \n" + j["description"]).lower()
    s = sum(w * min(txt.count(k), 3) for k, w in list(POS.items()) + list(LOC.items()) + list(NEG.items()))
    if any(k in j["title"].lower() for k in ["qa","test","recette","quality","tnr"]): s += 2
    if j["employment"] and "CONTRACTOR" in str(j["employment"]): s += 2.5
    else: s -= 6
    loc = (j.get("location") or "").lower()
    remote = any(k in txt for k in ["remote","télétravail","teletravail","full distance"])
    if not any(k in loc for k in ["france","île-de-france","ile-de-france","paris","issy","châtillon","chillon","sèvres","guidel","guyancourt","velizy","vélizy","rueil","massy","evry","évry","suresnes","neuilly","levallois","boulogne","courbevoie","puteaux","versailles","saint-denis","noisy","saclay","antony","bagneux","arcueil","castres","montreuil","fr"]) and not remote:
        s -= 4
    if any(k in j["title"].lower() for k in ["stage","alternance","junior","ppe"]): s -= 15
    m = re.search(r'(\d{3,4})\s*(?:€|eur|euros)?\s*/?\s*(?:jour|j\b|jours|tjm|/j)', txt)
    if m:
        j["tjm"] = m.group(1)
        if 400 <= int(m.group(1)) <= 900: s += 1.5
    try:
        d = datetime.date.fromisoformat(j["date_posted"][:10])
        age = (today - d).days
        j["age_days"] = age
        s += 2.5 if age <= 3 else 1.5 if age <= 7 else 0.5 if age <= 14 else (-2 if age > 30 else 0)
    except Exception:
        j["age_days"] = None
    j["keywords"] = sorted([k for k in POS if k in txt], key=lambda k: -POS[k])[:8]
    return round(s, 1)

def main():
    today = datetime.date.today()
    xml = get(SITEMAP)
    urls = [u for u in re.findall(r'<loc>(.*?)</loc>', xml) if "/job-mission/" in u]
    cand = [u for u in urls if any(k in u.lower() for k in KW) and not any(b in u.lower() for b in BAD)]
    print(f"{len(urls)} offres au sitemap, {len(cand)} candidates QA")
    jobs = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for j in ex.map(parse, cand):
            if j: jobs.append(j)
    seen, uniq = set(), []
    for j in jobs:
        k = (j["title"].lower()[:50], j["company"].lower())
        if k not in seen: seen.add(k); uniq.append(j)
    for j in uniq: j["score"] = score_job(j, today)
    uniq.sort(key=lambda x: -x["score"])
    out = os.path.join(CACHE, "fw_jobs_scored.json")
    json.dump(uniq, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"OK -> {out} : {len(uniq)} offres uniques")

if __name__ == "__main__":
    main()
