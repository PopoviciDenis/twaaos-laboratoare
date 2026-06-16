#!/bin/bash
set -e

mkdir -p rapoarte
DATA=$(date +%F)
RAPORT="rapoarte/$DATA.md"

MODIFICARI=$(git diff --name-only HEAD~1 2>/dev/null || true)

if [ -z "$MODIFICARI" ]; then
    echo "Nu există modificări Git recente sau repository-ul nu are commit-uri suficiente."
    exit 0
fi

REZULTAT=$(echo "$MODIFICARI" | gemini \
  -p "Generează un raport zilnic în limba română pe baza acestor fișiere modificate. Explică ce s-a lucrat, pe categorii, și ce pași urmează." \
  --output-format json)

RASPUNS=$(echo "$REZULTAT" | jq -r '.response')
TOKENI=$(echo "$REZULTAT" | jq -r '.stats.models | to_entries[0].value.tokens.total // "N/A"')

echo "$RASPUNS" > "$RAPORT"
echo "" >> "$RAPORT"
echo "---" >> "$RAPORT"
echo "Tokeni consumați: $TOKENI" >> "$RAPORT"

echo "Raport generat: $RAPORT"
