# Mission Scout — tableau de bord candidatures QA freelance

Site personnel de chasse de missions : collecte **automatique et légale** des offres,
scoring contre le CV, lettres pré-rédigées par IA, **l'envoi reste 100 % manuel**
(aucun bot sur LinkedIn — CGU section 8.2, risque de bannissement).

## Comment ça marche
1. `scripts/collect.py` lit le **sitemap public Free-Work** (robots.txt autorise la lecture),
   filtre les offres QA/test/recette et récupère les données structurées `JobPosting` (JSON-LD)
   de chaque fiche : titre, société, date, lieu, description, TJM.
2. Scoring pondéré contre le profil (recette/UAT/TNR, banque/facturation électronique,
   Jira-Xray, Playwright/Appium, IDF/remote, contrat freelance).
3. `scripts/generate_letters.py` (optionnel) pré-rédige pitch + lettre pour le top N via DeepSeek.
4. `scripts/build_data.py` régénère `data.js` ; le site (`index.html`) affiche, filtre, suit.

## Utiliser
- En local : ouvrir `index.html` (ou `python3 -m http.server 8777`).
- Rafraîchir les offres : `./refresh.sh` — et `./refresh.sh --push` pour publier sur GitHub Pages.

## Statuts & données perso
- Par défaut tout est stocké en **localStorage** (navigateur, jamais envoyé).
- **Supabase (optionnel, multi-appareils)** :
  1. Créer un projet gratuit sur https://supabase.com
  2. SQL Editor → coller et exécuter `supabase/schema.sql`
  3. Settings → API → copier **URL du projet** et la clé **anon** dans `config.js` (`SUPABASE_URL`, `SUPABASE_ANON_KEY`)
  4. Repousser (`git push`). Ne JAMAIS mettre la clé `service_role` dans `config.js`.

## Automatiser la fraîcheur des données
Tâche planifiée (cron Hermes ou launchd) chaque matin à 8 h :
```
/Users/m5max/mission-scout/refresh.sh --push && python3 /Users/m5max/mission-scout/scripts/generate_letters.py && python3 /Users/m5max/mission-scout/scripts/build_data.py && git -C /Users/m5max/mission-scout push
```

## Conformité
- Sources lues uniquement via flux/fichiers publics déclarés (sitemap, JSON-LD embarqué).
- Zéro scraping LinkedIn, zéro envoi automatisé — le bouton « postuler » reste humain.
- Volume poli : quelques centaines de requêtes/jour maximum sur Free-Work.
