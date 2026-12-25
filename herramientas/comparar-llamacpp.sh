#!/usr/bin/env bash
# comparar-llamacpp.sh — prueba una versión NUEVA de llama.cpp contra la actual ANTES de cambiar el enlace "actual".
#
#   herramientas/comparar-llamacpp.sh b13200                 (descarga la versión si no está y compara)
#   herramientas/comparar-llamacpp.sh b13200 /ruta/modelo.gguf
#
# Pasos que hace: 1) descarga la versión Vulkan de GitHub (ggml-org) a ~/.local/llama.cpp/<versión>,
# 2) libera la VRAM del servidor principal, 3) mide la actual y la nueva con llama-bench (leer 512 y escribir 64),
# 4) revisa reinicios de GPU. NO cambia nada: si la nueva va igual o mejor, el cambio lo haces tú:
#   ln -sfn <versión> ~/.local/llama.cpp/actual && systemctl --user restart llama-server
# Volver atrás: el mismo comando con la versión anterior.
# Referencia 2026-12-09 (Qwen3 8B): b12483 574/59.8 · b13099 568/58.9 → iguales.

set -euo pipefail
[[ $# -ge 1 ]] || { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
V="$1"; L=~/.local/llama.cpp
MODELO="${2:-$HOME/.local/share/llama-models/qwen3.5-9b-heretic/qwen3.5-9b-heretic-Q5_K_M.gguf}"

if [[ ! -x "$L/$V/llama-bench" ]]; then
  echo "Descargando llama.cpp $V (Vulkan, Linux x64) de GitHub ggml-org…"
  tmp=$(mktemp -d)
  curl -L --fail -s -o "$tmp/llama.tar.gz" "https://github.com/ggml-org/llama.cpp/releases/download/$V/llama-$V-bin-ubuntu-vulkan-x64.tar.gz"
  tar xzf "$tmp/llama.tar.gz" -C "$tmp"
  mv "$tmp/llama-$V" "$L/$V" && rm -rf "$tmp"
fi
echo "Versión actual: $(readlink "$L/actual") · nueva: $V · modelo: $(basename "$MODELO")"

# Liberar la VRAM del servidor principal (llama-server en el 8085)
curl -s 127.0.0.1:8085/models | python3 -I -c '
import json,sys,urllib.request
for m in json.load(sys.stdin).get("data",[]):
    if (m.get("status") or {}).get("value") not in (None,"unloaded"):
        urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8085/models/unload",json.dumps({"model":m["id"]}).encode(),{"Content-Type":"application/json"}))
        print("  descargado del servidor principal:",m["id"])' || true
systemctl --user stop rustingstrata 2>/dev/null || true
sleep 2

antes=$(journalctl -k --since today | grep -c 'ring .* timeout' || true)
for b in "$(readlink "$L/actual")" "$V"; do
  echo "== $b"
  "$L/$b/llama-bench" -m "$MODELO" -ngl 99 -fa 1 -p 512 -n 64 -r 1 2>&1 | grep -E 'pp512|tg64|error|failed' || true
done
echo "Reinicios de GPU nuevos: $(( $(journalctl -k --since today | grep -c 'ring .* timeout' || true) - antes ))"
