#!/usr/bin/env bash
# medir.sh — mide a cuántos tokens por segundo lee y escribe tu IA local, y prepara el resultado para compartirlo.
#   ./medir.sh                                          busca un servidor encendido en este PC
#   ./medir.sh --url http://127.0.0.1:11434 --modelo qwen3.5:9b     (11434 es el puerto de Ollama)
# No envía nada a ninguna parte: solo habla con tu propio servidor y escribe el resultado en pantalla.
exec python3 -I "$(dirname "$(realpath "$0")")/herramientas/medir.py" "$@"
