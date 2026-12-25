#!/usr/bin/env bash
# claude-modo [normal|local|or] — elige con qué cerebro trabaja el panel de Claude Code en VS Code.
# Después: abre una conversación NUEVA en el panel (o recarga la ventana: Ctrl+Shift+P → "Reload Window").
F="$HOME/.config/claude-modo"
if [[ "${1:-}" =~ ^(normal|local|or)$ ]]; then mkdir -p "$(dirname "$F")"; echo "$1" > "$F"; fi
M="$(tr -d '[:space:]' < "$F" 2>/dev/null || echo normal)"; M="${M:-normal}"
case "$M" in
  normal) echo "modo: normal → tu cuenta de Claude (gasta tokens)";;
  local)  echo "modo: local → Qwen4 en tu PC (gratis; la 1.ª respuesta tarda ~1-4 min)";;
  or)     echo "modo: or → OpenRouter, modelos gratis (tus textos van a la nube)";;
esac
[[ -n "${1:-}" ]] && echo "→ abre una conversación nueva en el panel para que se aplique"
