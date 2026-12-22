#!/bin/zsh
# Mission Scout — rafraîchissement quotidien (silencieux si rien de nouveau).
cd /Users/m5max/mission-scout || exit 1
OLD_N=$(python3 -c "import json;print(len(json.load(open('/Users/m5max/.hermes/cache/scratch/fw_jobs_scored.json'))))" 2>/dev/null || echo 0)
python3 scripts/collect.py >/dev/null || exit 1
NEW_N=$(python3 -c "import json;print(len(json.load(open('/Users/m5max/.hermes/cache/scratch/fw_jobs_scored.json'))))")
git add data.js 2>/dev/null
python3 scripts/build_data.py >/dev/null
LETTERS_ADDED=$(TOP_N=12 MIN_SCORE=22 python3 scripts/generate_letters.py 2>/dev/null | tail -1)
python3 scripts/build_data.py >/dev/null
git add data.js
if git diff --cached --quiet; then
  [ "$NEW_N" != "$OLD_N" ] && echo "Mission Scout : total $NEW_N offres (data déjà à jour)."
  exit 0
fi
git -c user.name="AtmanTest" -c user.email="atmantest@users.noreply.github.com" commit -qm "data: refresh $(date '+%F %H:%M')"
git push -q
echo "Mission Scout : $OLD_N -> $NEW_N offres. $LETTERS_ADDED — site publié : https://atmantest.github.io/mission-scout/"
