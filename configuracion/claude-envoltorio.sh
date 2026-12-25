#!/usr/bin/env bash
# claude-envoltorio — lo usa la extensión de VS Code (claudeCode.claudeProcessWrapper). Recibe la ruta de claude como $1.
# Lee el modo de ~/.config/claude-modo (normal | local | or) y prepara el entorno; luego arranca claude.
#   normal: no cambia nada (tu cuenta de Claude).  local: Qwen4 en tu PC.  or: OpenRouter gratis.
MODO="$(tr -d '[:space:]' < "$HOME/.config/claude-modo" 2>/dev/null || true)"
case "$MODO" in
  local)
    export ANTHROPIC_BASE_URL="http://127.0.0.1:8081" ANTHROPIC_AUTH_TOKEN="local" ANTHROPIC_API_KEY=""
    export ANTHROPIC_DEFAULT_OPUS_MODEL="qwen4-35b-a3b" ANTHROPIC_DEFAULT_SONNET_MODEL="qwen3.5-9b" ANTHROPIC_DEFAULT_HAIKU_MODEL="nemotron-e4b"
    export ANTHROPIC_CUSTOM_MODEL_OPTION="qwen4-rapido" ANTHROPIC_CUSTOM_MODEL_OPTION_NAME="Qwen4 rápido (local)"
    export ANTHROPIC_CUSTOM_MODEL_OPTION_DESCRIPTION="Qwen4 Heretic en tu PC, ~2x más rápido; sin visión"
    export CLAUDE_CODE_EFFORT_LEVEL=auto CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 API_TIMEOUT_MS=1800000 ;;
  or)
    CLAVE="$HOME/.config/openrouter/clave"
    [ -s "$CLAVE" ] || { echo "claude-envoltorio: falta $CLAVE" >&2; exit 1; }
    export ANTHROPIC_BASE_URL="https://openrouter.ai/api" ANTHROPIC_AUTH_TOKEN="$(tr -d '[:space:]' < "$CLAVE")" ANTHROPIC_API_KEY=""
    export ANTHROPIC_DEFAULT_OPUS_MODEL="nvidia/nemotron-3.5-super-vl:free" ANTHROPIC_DEFAULT_SONNET_MODEL="nvidia/nemotron-3.5-super-vl:free" ANTHROPIC_DEFAULT_HAIKU_MODEL="nvidia/nemotron-3.5-lightning:free"
    export ANTHROPIC_CUSTOM_MODEL_OPTION="z-ai/glm-5.3:free" ANTHROPIC_CUSTOM_MODEL_OPTION_NAME="GLM 5.3 (OpenRouter gratis)"
    export ANTHROPIC_CUSTOM_MODEL_OPTION_DESCRIPTION="Si Nemotron falla; a veces saturado (429)"
    export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 ;;
esac
# En local/or: permisos automáticos (archivo aparte, settings.json no se toca). $1 es la ruta de claude.
if [ "$MODO" = local ] || [ "$MODO" = or ]; then
  CLAUDE="$1"; shift
  set -- "$CLAUDE" --settings "$HOME/.config/claude-or/permisos.json" "$@"
fi
exec "$@"
