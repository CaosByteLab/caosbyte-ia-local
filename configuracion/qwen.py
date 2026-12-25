#!/usr/bin/env python3
"""qwen — chat en la terminal con los modelos locales (llama-server en 127.0.0.1:8081).

  qwen                             chat interactivo con Qwen3.5 9B (recuerda la conversación)
  qwen "pregunta"                  una sola respuesta y termina
  cat archivo | qwen "resume"      le pasa el contenido del archivo junto a la pregunta
  qwen foto.png "¿qué es esto?"    con una imagen (Qwen3.5 9B o Nemotron la ven)
  qwen -9b ...                     Qwen3.5 9B: el principal, razona bien y ve imágenes (~40 tok/s; también -8b)
  qwen -n ...                      Nemotron E4B: el rápido, ve imágenes (~58 tok/s; también -4b)
  qwen -q4 ...                     Qwen4 35B (el que más sabe, sin censura, 32k de contexto; ~15 tok/s)
  qwen -q4p ...                    Qwen4 35B pensante: razona antes de responder (física, mates; tarda minutos)
  qwen -q4r ...                    Qwen4 rápido (PolyStrata): ~2 veces más rápido que -q4 y lee igual; sin parche LoRA (7/8 sin censura)

Dentro del chat:  /nuevo = olvidar la conversación · /salir (o Ctrl+D) = terminar
"""
import base64
import json
import mimetypes
import os
import select
import sys
import urllib.error
import urllib.request

URL = os.environ.get("QWEN_URL", "http://127.0.0.1:8081/v1/chat/completions")
MODELOS = {"-9b": "qwen3.5-9b", "-8b": "qwen3.5-9b", "-n": "nemotron-e4b", "-4b": "nemotron-e4b", "-g": "qwen3.5-9b", "-q4": "qwen4-35b-a3b", "-q4p": "qwen4-35b-a3b-pensante", "-q4r": "qwen4-rapido"}
VISION = MODELOS["-9b"]
CON_VISION = {"qwen3.5-9b", "nemotron-e4b"}
SYSTEM = ("Responde siempre en español. Da respuestas completas y bien explicadas: ve al grano, pero no omitas pasos importantes. "
          "Al escribir código, entrega soluciones completas y funcionales, sin repetir bloques casi iguales.")
IMAGENES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
CIAN, GRIS, RESET = "\033[36m", "\033[90m", "\033[0m"
if not sys.stdout.isatty():
    CIAN = GRIS = RESET = ""


def preguntar(modelo, mensajes):
    """Envía la conversación y va imprimiendo la respuesta según llega."""
    datos = json.dumps({"model": modelo, "messages": mensajes, "stream": True}).encode()
    req = urllib.request.Request(URL, datos, {"Content-Type": "application/json"})
    texto = []
    pensando = False
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for linea in r:
                linea = linea.decode().strip()
                if not linea.startswith("data:") or linea.endswith("[DONE]"):
                    continue
                delta = json.loads(linea[5:])["choices"][0]["delta"]
                if delta.get("reasoning_content") and not texto and not pensando:
                    pensando = True
                    print(f"{GRIS}(pensando… puede tardar unos minutos){RESET}", flush=True)
                trozo = delta.get("content") or ""
                if not texto:  # quita los saltos de línea iniciales (restos del <think> vacío)
                    trozo = trozo.lstrip()
                    if not trozo:
                        continue
                print(trozo, end="", flush=True)
                texto.append(trozo)
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors="replace")[:300]
        sys.exit(f"\nllama-server respondió con error {e.code}: {detalle}")
    except urllib.error.URLError as e:
        sys.exit(
            f"\nNo puedo conectar con llama-server ({e.reason}).\n"
            "¿Está encendido?  systemctl --user status llama-server"
        )
    print()
    return "".join(texto).strip()


def contenido_con_imagenes(texto, imagenes):
    if not imagenes:
        return texto
    partes = [{"type": "text", "text": texto or "Describe la imagen."}]
    for ruta in imagenes:
        tipo = mimetypes.guess_type(ruta)[0] or "image/png"
        with open(ruta, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        partes.append({"type": "image_url", "image_url": {"url": f"data:{tipo};base64,{b64}"}})
    return partes


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return

    modelo = os.environ.get("QWEN_MODEL", MODELOS["-9b"])
    imagenes, palabras = [], []
    for a in args:
        if a in MODELOS:
            modelo = MODELOS[a]
        elif a.lower().endswith(IMAGENES) and os.path.isfile(a):
            imagenes.append(a)
        else:
            palabras.append(a)
    if imagenes and modelo not in CON_VISION:
        modelo = VISION  # solo Qwen3.5 9B y Nemotron ven imágenes
    pregunta = " ".join(palabras)

    entrada = ""
    if not sys.stdin.isatty():
        # Con pregunta, solo lee la tubería si llegan datos (evita quedarse colgado esperando).
        if not (pregunta or imagenes) or select.select([sys.stdin], [], [], 1.0)[0]:
            entrada = sys.stdin.read()

    mensajes = [{"role": "system", "content": SYSTEM}]
    if pregunta or entrada or imagenes:  # modo de una sola respuesta
        texto = f"{pregunta}\n\n{entrada}".strip() if entrada else pregunta
        mensajes.append({"role": "user", "content": contenido_con_imagenes(texto, imagenes)})
        preguntar(modelo, mensajes)
        return

    nombre = {"qwen3.5-9b": "Qwen3.5 9B", "nemotron-e4b": "Nemotron E4B"}.get(modelo, modelo)
    print(f"{GRIS}Qwen local ({nombre}) · /nuevo para empezar de cero · /salir o Ctrl+D para terminar{RESET}")
    while True:
        try:
            texto = input(f"{CIAN}tú ›{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not texto:
            continue
        if texto in ("/salir", "/exit", "/q"):
            break
        if texto == "/nuevo":
            mensajes = mensajes[:1]
            print(f"{GRIS}(conversación borrada){RESET}")
            continue
        mensajes.append({"role": "user", "content": texto})
        try:
            respuesta = preguntar(modelo, mensajes)
        except KeyboardInterrupt:
            print(f"\n{GRIS}(respuesta interrumpida){RESET}")
            mensajes.pop()
            continue
        mensajes.append({"role": "assistant", "content": respuesta})


if __name__ == "__main__":
    main()
