#!/usr/bin/env bash
# instalar.sh — tu primera IA local en Linux: llama.cpp (Vulkan) + un modelo que quepa en tu gráfica + una pregunta de prueba.
#
#   ./instalar.sh                      mira tu PC, te dice el plan y pregunta antes de descargar
#   ./instalar.sh --simular            solo mira y enseña el plan; no descarga ni crea nada
#   ./instalar.sh --modelo 4b          elige tú el modelo: 4b, 9b o 9b-q5
#   ./instalar.sh --carpeta /otro/sitio  (por defecto ~/ia-local)      --si  no pregunta
#
# Todo queda en una sola carpeta. No usa sudo, no instala servicios y no toca nada fuera de ella.
# Para desinstalar, borra esa carpeta. Lo que hace, explicado: docs/02-montar-llama-cpp.md
set -euo pipefail

VERSION=b13099      # la versión con la que se midió todo en este repositorio
HUELLA=50d54102235e546f6602e068d76ae369bfe530c4c643a5f8f3c17534edb99b28   # sha256 que publica GitHub para ese archivo
AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); CARPETA="$HOME/ia-local"; MODELO=""; SI=0; SIMULAR=0
di() { printf '%s\n' "$*"; }; falla() { printf 'No puedo seguir: %s\n' "$*" >&2; exit 1; }
while (( $# )); do case "$1" in
  --modelo) MODELO="${2:?falta 4b, 9b o 9b-q5}"; shift 2;;
  --carpeta) CARPETA="${2:?falta la carpeta}"; shift 2;;
  --si) SI=1; shift;;
  --simular) SIMULAR=1; shift;;
  -h|--ayuda|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0;;
  *) falla "no conozco la opción «$1» (prueba --ayuda)";;
esac; done
CARPETA=$(realpath -m -- "$CARPETA")
[[ "$CARPETA" != *[[:space:]]* ]] || falla "la carpeta tiene espacios y llama.cpp se lía con ellos: $CARPETA"

di "1/5 · Miro tu PC"
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || falla "este instalador es para Linux de 64 bits (x86_64)."
for p in curl tar python3 sha256sum; do command -v "$p" >/dev/null || falla "falta el programa «$p». Instálalo con tu gestor de paquetes."; done
vram=0
for f in /sys/class/drm/card*/device/mem_info_vram_total; do [[ -r $f ]] && v=$(( $(<"$f") / 1048576 )) && (( v > vram )) && vram=$v; done
if command -v nvidia-smi >/dev/null; then v=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | sort -n | tail -1 || true); [[ $v =~ ^[0-9]+$ ]] && (( v > vram )) && vram=$v; fi
ram=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)
di "      Memoria de la gráfica: $( (( vram )) && echo "$vram MiB" || echo "no la pude leer")  ·  RAM: $ram MiB"
compgen -G '/usr/lib*/libvulkan.so.1' >/dev/null || compgen -G '/usr/lib/*/libvulkan.so.1' >/dev/null || falla "no encuentro Vulkan (libvulkan.so.1).
  Arch/CachyOS: sudo pacman -S vulkan-icd-loader vulkan-radeon     Ubuntu/Debian: sudo apt install libvulkan1 mesa-vulkan-drivers
  (con NVIDIA, su driver normal ya trae lo demás)"

if [[ -z $MODELO ]]; then
  if (( vram >= 10000 )); then MODELO=9b-q5; elif (( vram >= 7500 )); then MODELO=9b; else MODELO=4b; fi
fi
case "$MODELO" in
  4b)    REPO=unsloth/Qwen3.5-4B-GGUF; GGUF=Qwen3.5-4B-Q4_K_M.gguf; GB=2.7;;
  9b)    REPO=unsloth/Qwen3.5-9B-GGUF; GGUF=Qwen3.5-9B-Q4_K_M.gguf; GB=5.7;;
  9b-q5) REPO=unsloth/Qwen3.5-9B-GGUF; GGUF=Qwen3.5-9B-Q5_K_M.gguf; GB=6.6;;
  *) falla "--modelo tiene que ser 4b, 9b o 9b-q5";;
esac

di "2/5 · El plan"
di "      Programa: llama.cpp $VERSION, versión Vulkan (37 MB), de github.com/ggml-org/llama.cpp"
di "      Modelo:   $GGUF ($GB GB), de huggingface.co/$REPO"
di "      Carpeta:  $CARPETA"
(( SIMULAR )) && { di "Simulación: no he descargado ni creado nada."; exit 0; }
if (( ! SI )); then read -rp "      ¿Sigo? [s/N] " r || r=; [[ $r == [sS]* ]] || { di "No he tocado nada."; exit 0; }; fi
mkdir -p "$CARPETA/modelos"

di "3/5 · Programa"
LL="$CARPETA/llama.cpp/$VERSION"
if [[ -x $LL/llama-server ]]; then di "      Ya estaba."; else
  tmp=$(mktemp -d "$CARPETA/descarga.XXXXXX"); trap 'rm -rf -- "$tmp"' EXIT
  curl -L --fail --retry 3 -# -o "$tmp/llama.tar.gz" "https://github.com/ggml-org/llama.cpp/releases/download/$VERSION/llama-$VERSION-bin-ubuntu-vulkan-x64.tar.gz"
  echo "$HUELLA  $tmp/llama.tar.gz" | sha256sum -c --quiet - || falla "la descarga no coincide con la huella publicada. No la uso."
  mkdir -p "$tmp/llama" "$CARPETA/llama.cpp"; tar xzf "$tmp/llama.tar.gz" -C "$tmp/llama" --strip-components=1; mv "$tmp/llama" "$LL"
fi
gpu=$("$LL/llama-server" --list-devices 2>/dev/null | grep -m1 -iE '^ *vulkan[0-9]' | sed 's/^ *//' || true)
di "      Gráfica que ve llama.cpp: ${gpu:-ninguna. Funcionará con el procesador, pero lento}"

libre=$(sed -nE 's/.*, ([0-9]+) MiB free.*/\1/p' <<<"$gpu"); hace_falta=$(awk -v g="$GB" 'BEGIN{print int(g*954+900)}')
if [[ -n $libre ]] && (( libre < hace_falta )); then di "      Aviso: la gráfica tiene $libre MiB libres y este modelo quiere unos $hace_falta. Cierra juegos, el navegador u otra IA, o usa --modelo 4b."; fi

di "4/5 · Modelo"
MODELOS_DIR="$CARPETA/modelos" python3 -I "$AQUI/herramientas/descargar.py" "$REPO" "$GGUF" .

ini="$CARPETA/modelos.ini"
if [[ -e $ini ]] && ! grep -qF "$GGUF" "$ini"; then ini="$CARPETA/modelos-$MODELO.ini"; di "      Ya tenías un modelos.ini: lo dejo como está y escribo $(basename "$ini")."; fi
[[ -e $ini ]] || cat > "$ini" <<INI
; Ajustes de tus modelos. Cada bloque es un modelo; las claves son las opciones de llama-server sin los guiones.
[*]
n-gpu-layers = 99
flash-attn = on
cache-type-k = q8_0
cache-type-v = q8_0
parallel = 1
jinja = true
reasoning = off

[qwen3.5-$MODELO]
model = $CARPETA/modelos/$GGUF
ctx-size = 16384
temp = 0.7
top-p = 0.8
top-k = 20
INI
arranca="$CARPETA/arrancar.sh"; [[ $ini == "$CARPETA/modelos.ini" ]] || arranca="$CARPETA/arrancar-$MODELO.sh"
cat > "$arranca" <<SH
#!/usr/bin/env bash
# Enciende tu IA local. Chat: http://127.0.0.1:\${PUERTO:-8090}  ·  Para apagarla: Ctrl+C
exec "$LL/llama-server" --models-preset "$ini" --models-max 1 --host 127.0.0.1 --port "\${PUERTO:-8090}" "\$@"
SH
chmod +x "$arranca"

di "5/5 · Primera pregunta"
puerto=8090; while (exec 3<>"/dev/tcp/127.0.0.1/$puerto") 2>/dev/null; do puerto=$((puerto + 1)); done
PUERTO=$puerto "$arranca" > "$CARPETA/primera-vez.log" 2>&1 & servidor=$!
trap 'kill "$servidor" 2>/dev/null || true; wait "$servidor" 2>/dev/null || true; [[ -z ${tmp:-} ]] || rm -rf -- "$tmp"' EXIT
python3 -I - "$puerto" "qwen3.5-$MODELO" <<'PY' || falla "el modelo no contestó. Mira $CARPETA/primera-vez.log y docs/06-problemas-y-soluciones.md"
import json, sys, time, urllib.request
base, modelo = f"http://127.0.0.1:{sys.argv[1]}", sys.argv[2]
for _ in range(60):
    try: urllib.request.urlopen(base + "/health", timeout=2); break
    except OSError: time.sleep(1)
def pide(texto, n):
    b = {"model": modelo, "max_tokens": n, "messages": [{"role": "user", "content": texto}]}
    return json.load(urllib.request.urlopen(urllib.request.Request(base + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=600))
pide("Hola", 5)   # la primera petición carga el modelo: no se cuenta
r = pide("Explica en tres frases qué es la memoria de una gráfica.", 200)
v = r.get("timings", {}).get("predicted_per_second", 0)
print("\n" + r["choices"][0]["message"]["content"].strip() + f"\n\n      Escribió a {v:.0f} tokens por segundo. Un humano lee a unos 5 o 6.")
PY
di ""
di "Listo. Para usarla:   $arranca"
di "y abre en el navegador http://127.0.0.1:8090 (solo se puede entrar desde este PC)."
di "Con ella encendida, mide tu PC:   $AQUI/medir.sh"
