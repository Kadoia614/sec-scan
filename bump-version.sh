#!/bin/bash
# Incrementa a versão em 1. Cada numerador vai até 999 antes de virar o de cima:
#
#   1.0.0 -> 1.0.1 -> ... -> 1.0.999 -> 1.1.0 -> ... -> 1.999.999 -> 2.0.0
#
# Não é semver: o último número não significa "correção", significa "mais um
# commit". A versão responde "qual commit está rodando no deploy", e para isso
# um contador contínuo serve melhor do que decidir, a cada commit, se aquilo
# foi feature ou fix.
#
# O arquivo VERSION da raiz é a fonte autoritativa (lida por
# stratasec.settings.VERSION). Rode ANTES de commitar e inclua o VERSION no
# mesmo commit: a versão tem de apontar para o commit que a carrega.
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FILE="${DIR}/VERSION"
CURRENT="$(tr -d ' \n\r' < "$FILE")"

IFS='.' read -r MAJOR MINOR PATCH <<< "$CURRENT"

PATCH=$((PATCH + 1))
if [ "$PATCH" -gt 999 ]; then
    PATCH=0
    MINOR=$((MINOR + 1))
fi
if [ "$MINOR" -gt 999 ]; then
    MINOR=0
    MAJOR=$((MAJOR + 1))
fi

NEXT="${MAJOR}.${MINOR}.${PATCH}"
printf '%s\n' "$NEXT" > "$FILE"
echo "$CURRENT -> $NEXT"
