#!/usr/bin/env bash
# vigilante-gpu.sh — ejecuta cualquier prueba y la detiene en cuanto la GPU se reinicia (amdgpu "ring ... timeout").
#
#   herramientas/vigilante-gpu.sh python3 -I examenes/examen.py candidato
#   herramientas/vigilante-gpu.sh ~/.local/rustingstrata/v1.8.5/rustingstrata calibrate --model ...
#
# Por qué: la RX 5700 XT (RDNA1) se reinicia si un trabajo de la GPU dura demasiado (lectura de prompts muy largos,
# motores nuevos). Un reinicio aislado se recupera; varios seguidos pueden colgar el escritorio. Mejor parar al primero.

set -u
[[ $# -ge 1 ]] || { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
contar() { journalctl -k --since today --no-pager 2>/dev/null | grep -c 'ring .* timeout'; }
inicio=$(contar)
echo "[vigilante] reinicios de GPU hoy antes de empezar: $inicio. Ejecutando: $*"
setsid "$@" &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
  if (( $(contar) > inicio )); then
    echo "[vigilante] ⚠️ REINICIO DE GPU DETECTADO: detengo la prueba."
    kill -- -"$pid" 2>/dev/null || kill "$pid"
    sleep 2
    journalctl -k --since "-2min" --no-pager | grep -iE 'ring .* timeout|gpu reset|amdgpu' | tail -5
    exit 99
  fi
  sleep 3
done
wait "$pid"; codigo=$?
echo "[vigilante] terminó con código $codigo · reinicios de GPU nuevos: $(( $(contar) - inicio ))"
exit $codigo
