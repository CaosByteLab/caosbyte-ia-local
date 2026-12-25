#!/usr/bin/env bash
# medir-poly.sh NOMBRE CONFIG.json MODELO_ID — arranca el servidor de PolyStrata (8082), mide con bench.py y lo para.
set -u
P="/mnt/nuevovol/IA Local/motores/polystrata-v0.2.20-poly.16"
D=~/Proyectos/pruebas-ia-local/resultados/2026-12-19-motores-moe
S=/tmp/claude-1000/-home-usuario-Proyectos-pruebas-ia-local/00395fbc-edd0-4938-af07-3043f2b93266/scratchpad
c=/sys/class/drm/card1/device
NOMBRE=$1 CONFIG=$2 MODELO=$3

( cd "$P/repo/terminal" && exec .venv/bin/python serve/server.py --engine strata --config "$CONFIG" \
    --host 127.0.0.1 --port 8082 --no-api-key --offline ) > "$D/poly-server-$NOMBRE.log" 2>&1 &
SRV=$!
for i in $(seq 1 100); do
  curl -s -m 2 127.0.0.1:8082/v1/models | grep -q '"loaded"' && break
  kill -0 $SRV 2>/dev/null || { echo "[$NOMBRE] el servidor terminó al arrancar"; tail -5 "$D/poly-server-$NOMBRE.log"; exit 1; }
  sleep 3
done
echo "[$NOMBRE] listo tras ~$((i*3)) s · VRAM $(( $(cat $c/mem_info_vram_used)/1048576 )) MiB"
( while true; do echo "$(date +%T) $(( $(cat $c/mem_info_vram_used)/1048576 )) $(cat $c/gpu_busy_percent)"; sleep 2; done ) > "$D/vram-$NOMBRE.log" &
V=$!
timeout 1800 python -I "$S/censura-api.py" http://127.0.0.1:8082/v1 "$MODELO" "$D/censura-$NOMBRE.json" ${4:-}
kill $V; kill $SRV; sleep 6
pgrep -x strata-poly >/dev/null && { echo "[$NOMBRE] el motor sigue vivo: lo paro"; pkill -P $SRV; sleep 3; }
echo "[$NOMBRE] VRAM máx $(sort -k2 -n "$D/vram-$NOMBRE.log" | tail -1 | cut -d' ' -f2) MiB · VRAM ahora $(( $(cat $c/mem_info_vram_used)/1048576 )) MiB · reinicios hoy $(journalctl -k --since today | grep -c 'ring .* timeout')"
grep -E "experts in VRAM|loaded in" "$D/poly-server-$NOMBRE.log" | head -2 | cut -c1-200
