#!/usr/bin/env bash
# pdf-a-texto — convierte un PDF (escaneado o digital), imagen, DOCX o PPTX a Markdown con OCRia-nano (LiteParse), en local y por CPU.
#
#   pdf-a-texto examen.pdf               imprime el Markdown en pantalla
#   pdf-a-texto examen.pdf examen.md     lo guarda en un archivo
#   pdf-a-texto examen.pdf - 2-3         solo las páginas 2 a 3 (en pantalla)
#
# Bien: texto impreso, tablas, títulos. Regular: fórmulas químicas/matemáticas. Mal: escritura a mano.
# Licencia de OCRia-nano: uso personal y en tu trabajo sí; NO para vender un servicio de OCR/digitalización.

set -euo pipefail
LIT="$(command -v lit || echo "$HOME/.local/bin/lit")"
[[ $# -ge 1 && -f "$1" ]] || { sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

entrada="$1"; salida="${2:--}"; paginas="${3:-}"
args=(parse "$entrada" --format markdown --ocr-language spa -q)
[[ -n "$paginas" ]] && args+=(--target-pages "$paginas")

if [[ "$salida" == "-" ]]; then
  tmp="$(mktemp --suffix=.md)"; trap 'rm -f "$tmp"' EXIT
  "$LIT" "${args[@]}" -o "$tmp" >/dev/null 2>&1
  cat "$tmp"
else
  "$LIT" "${args[@]}" -o "$salida" >/dev/null 2>&1
  echo "Guardado en: $salida ($(wc -c < "$salida") caracteres)" >&2
fi
