#!/bin/zsh
# Rafraîchit les offres et régénère le site. Option : git push pour publier.
cd "$(dirname "$0")"
python3 scripts/collect.py && python3 scripts/build_data.py
if [ "$1" = "--push" ]; then
  git add data.js && git commit -m "data: refresh $(date +%F\ %H:%M)" && git push
fi
