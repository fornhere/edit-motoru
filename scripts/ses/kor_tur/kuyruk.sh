#!/usr/bin/env bash
# Hazırlanmış kör incelemeler. Her istem ayrı klasörde, tek deneme.
set -euo pipefail
[[ $# -gt 0 ]] || { echo "En az bir istem.txt gerekli." >&2; exit 2; }
K=$(dirname "$(realpath "$0")")
sonuc=0
for istem in "$@"; do
  dizin=$(dirname "$(realpath "$istem")")
  if ! python3 "$K/../../astra.py" sor "$istem" "$dizin/yanit.md" 2>"$dizin/astra.log"; then
    echo "İnceleme açık: $istem ($dizin/astra.log)" >&2
    sonuc=1
  fi
done
exit "$sonuc"
