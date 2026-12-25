#!/usr/bin/env bash
# claude-local — Claude Code con tu Qwen4 LOCAL (gratis, sin internet, sin tokens). Solo en esta ventana:
# el `claude` normal y claude-or no se tocan.   Úsalo para proyectos ligeros: scripts, páginas, arreglos pequeños.
#
#   claude-local                 Qwen4 35B con herramientas (el que hace de verdad el trabajo)
#   claude-local --model sonnet  Qwen3.5 9B (más rápido, menos listo)
#   claude-local -p "pregunta"   una sola respuesta
# Va por el coordinador (8081): apaga solo el motor que estorbe. La 1.ª petición tarda ~1-2 min (carga + leer las instrucciones).
set -euo pipefail
export ANTHROPIC_BASE_URL="http://127.0.0.1:8081"
export ANTHROPIC_AUTH_TOKEN="local"
export ANTHROPIC_API_KEY=""
export ANTHROPIC_DEFAULT_OPUS_MODEL="qwen4-35b-a3b"
export ANTHROPIC_DEFAULT_SONNET_MODEL="qwen3.5-9b"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="nemotron-e4b"
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
export API_TIMEOUT_MS=1800000
export CLAUDE_CODE_EFFORT_LEVEL=auto   # no manda "effort": la plantilla de Qwen4 lo rechaza con el razonamiento apagado
echo -e "\033[90m[claude-local] Claude Code con IA local · opus=Qwen4 35B · sonnet=Qwen3.5 9B · haiku=Nemotron E4B\033[0m" >&2
CLAUDE_BIN="$(command -v claude || echo "$HOME/.local/bin/claude")"
exec "$CLAUDE_BIN" --settings "$HOME/.config/claude-or/permisos.json" --model opus "$@"   # permisos automáticos solo aquí
