#!/usr/bin/env bash
# claude-or — abre Claude Code usando modelos GRATIS de OpenRouter, solo en esta ventana.
# Tu `claude` normal y la extensión de VS Code siguen usando tu cuenta de Claude: aquí no se toca settings.json.
#
#   claude-or                 sesión interactiva (modelo por defecto: opus = Nemotron 3 Ultra)
#   claude-or --model sonnet  usar el modelo mapeado a sonnet
#   claude-or -p "pregunta"   una sola respuesta
#   claude-or --modelos       ver qué modelos gratis hay ahora en OpenRouter
#
# Atajos (primer argumento) para arrancar con otro modelo gratis (lista revisada el 2026-12-21):
#   claude-or glm             z-ai/glm-5.3:free                    (1M de contexto)
#   claude-or intellect       prime-intellect/intellect-4:free     (1M)
#   claude-or gemma           google/gemma-4-31b-it:free           (262k)
#   claude-or gemma-rapido    google/gemma-4-26b-a4b-it:free       (262k)
#   claude-or flint           recursive/flint-v1.1:free            (262k)
#   claude-or ultra | super | lightning   los tres Nemotron de siempre
#   Dentro de la sesión también vale:  /model z-ai/glm-5.3:free   (cualquier id de --modelos)
#
# Para cambiar los modelos, edita las tres líneas ANTHROPIC_DEFAULT_*_MODEL de abajo.

set -euo pipefail
CLAVE_ARCHIVO="$HOME/.config/openrouter/clave"
if [[ ! -s "$CLAVE_ARCHIVO" ]]; then
  echo "No encuentro tu clave de OpenRouter en $CLAVE_ARCHIVO" >&2; exit 1
fi

if [[ "${1:-}" == "--modelos" ]]; then
  curl -s https://openrouter.ai/api/v1/models | python3 -I -c '
import json, sys
for m in json.load(sys.stdin)["data"]:
    if m["id"].endswith(":free") or m["id"] == "openrouter/free":
        herr = "sí" if "tools" in (m.get("supported_parameters") or []) else "NO"
        ctx = (m.get("context_length") or 0) // 1000
        print("  %-55s herramientas: %-3s contexto: %dk" % (m["id"], herr, ctx))'
  exit 0
fi

MODELO_INICIAL="opus"
case "${1:-}" in
  glm)          MODELO_INICIAL="z-ai/glm-5.3:free"; shift ;;
  intellect)    MODELO_INICIAL="prime-intellect/intellect-4:free"; shift ;;
  gemma)        MODELO_INICIAL="google/gemma-4-31b-it:free"; shift ;;
  gemma-rapido) MODELO_INICIAL="google/gemma-4-26b-a4b-it:free"; shift ;;
  flint)        MODELO_INICIAL="recursive/flint-v1.1:free"; shift ;;
  ultra)        MODELO_INICIAL="opus"; shift ;;
  super)        MODELO_INICIAL="sonnet"; shift ;;
  lightning)    MODELO_INICIAL="haiku"; shift ;;
esac

export ANTHROPIC_BASE_URL="https://openrouter.ai/api"
export ANTHROPIC_AUTH_TOKEN="$(tr -d '[:space:]' < "$CLAVE_ARCHIVO")"
export ANTHROPIC_API_KEY=""                       # vacío a propósito: evita conflicto con la cuenta de Claude

export ANTHROPIC_DEFAULT_OPUS_MODEL="nvidia/nemotron-3-ultra-550b-a55b:free"
export ANTHROPIC_DEFAULT_SONNET_MODEL="nvidia/nemotron-3.5-super-vl:free"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="nvidia/nemotron-3.5-lightning:free"   # 2026-12-19: ERNIE 5.5 Flash dejó de ser gratis

export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1  # menos peticiones extra = menos errores de límite (429)

echo -e "\033[90m[claude-or] Claude Code con OpenRouter gratis · arranca con: $MODELO_INICIAL · opus=Nemotron 3 Ultra · sonnet=Nemotron 3.5 Super · haiku=Nemotron 3.5 Lightning\033[0m" >&2
CLAUDE_BIN="$(command -v claude || echo "$HOME/.local/bin/claude")"   # ruta completa: la Terminal de la IA local no tiene ~/.local/bin en su PATH
exec "$CLAUDE_BIN" --settings "$HOME/.config/claude-or/permisos.json" --model "$MODELO_INICIAL" "$@"   # permisos automáticos solo aquí (no en settings.json)
