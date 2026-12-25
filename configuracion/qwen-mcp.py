#!/usr/bin/env python3
"""Servidor MCP (stdio) que deja a Claude Code delegar tareas simples al Qwen local.

Pensado para tareas de "leer mucho y devolver poco": Qwen lee los archivos aquí,
en el PC, y Claude solo recibe la respuesta corta, ahorrando contexto/tokens.
Habla con el llama-server del usuario (router en 127.0.0.1:8081).
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8081/v1/chat/completions"
MODELOS = {"9b": "qwen3.5-9b", "rapido": "nemotron-e4b"}
HOME = Path.home().resolve()
MAX_CHARS = 80000  # ~25k tokens: deja sitio a la respuesta dentro de los 32k de contexto

TOOL = {
    "name": "qwen_local",
    "description": (
        "Delegate a simple, low-stakes text task to the user's local Qwen3.5 9B model (free, runs on their GPU, ~40 tok/s; 'rapido' = Nemotron E4B, ~58 tok/s). "
        "Best for READ-HEAVY tasks where you only need a short result: summarizing or triaging a long log/file, "
        "extracting items from a large text, first-pass explanation of a long file, translation, generating test data. "
        "Pass file paths in `archivos` so Qwen reads them locally and their contents never enter your context. "
        "It is a ~9B model: it can be wrong, invents facts and makes logic errors — do NOT use it for code you will ship, "
        "security decisions, or anything you cannot cheaply verify. Context is 32k tokens for both; logs and code "
        "take ~2 characters per token, so roughly 55k characters of log fit. Oversized input is truncated automatically "
        "(only the beginning is read) and the reply says so — pre-cut large logs (e.g. tail) to the part that matters."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "tarea": {"type": "string", "description": "Instruction for Qwen. Be explicit about the desired output format and length. Spanish or English."},
            "archivos": {"type": "array", "items": {"type": "string"}, "description": "Optional absolute paths (inside the user's home) whose contents Qwen should read."},
            "modelo": {"type": "string", "enum": ["9b", "rapido"], "description": "9b (default, Qwen3.5 9B, smarter and more honest) or rapido (Nemotron E4B, faster)."},
            "max_tokens": {"type": "integer", "description": "Max answer length in tokens (default 1200)."},
        },
        "required": ["tarea"],
    },
}


def leer_archivos(rutas):
    partes, total, avisos = [], 0, []
    for r in rutas or []:
        p = Path(r).expanduser().resolve()
        if p != HOME and HOME not in p.parents:
            avisos.append(f"{r}: fuera de la carpeta personal, omitido")
            continue
        if not p.is_file():
            avisos.append(f"{r}: no existe o no es un archivo")
            continue
        if p.suffix.lower() in (".pdf", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".webp"):
            try:  # documentos: a Markdown con OCRia-nano (pdf-a-texto), en CPU
                res = subprocess.run([str(Path.home() / ".local/bin/pdf-a-texto"), str(p)],
                                     capture_output=True, text=True, timeout=600)
                texto = res.stdout
            except Exception as e:
                avisos.append(f"{r}: no pude convertirlo a texto ({e})")
                continue
            if not texto.strip():
                avisos.append(f"{r}: la conversión no extrajo texto")
                continue
            avisos.append(f"{r}: convertido con pdf-a-texto (OCR: la escritura a mano y las fórmulas pueden salir mal)")
        else:
            datos = p.read_bytes()
            if b"\x00" in datos[:4096]:
                avisos.append(f"{r}: binario, omitido")
                continue
            texto = datos.decode("utf-8", errors="replace")
        libre = MAX_CHARS - total
        if libre <= 0:
            avisos.append(f"{r}: omitido, se alcanzó el límite de {MAX_CHARS} caracteres")
            continue
        if len(texto) > libre:
            avisos.append(f"{r}: recortado a {libre} de {len(texto)} caracteres")
            texto = texto[:libre]
        total += len(texto)
        partes.append(f"=== ARCHIVO: {p} ===\n{texto}")
    return "\n\n".join(partes), avisos


def pedir(modelo, max_tokens, prompt):
    body = json.dumps({
        "model": modelo,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": "Eres un asistente preciso. Responde solo lo que se pide, sin relleno. Si algo no está en el texto, dilo; no inventes."},
            {"role": "user", "content": prompt},
        ],
    }).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def llamar_qwen(args):
    contenido, avisos = leer_archivos(args.get("archivos"))
    modelo = MODELOS.get(args.get("modelo") or "9b", MODELOS["9b"])
    max_tokens = int(args.get("max_tokens") or 1200)
    t0 = time.time()
    for intento in range(3):
        prompt = args["tarea"] + (f"\n\n{contenido}" if contenido else "")
        try:
            d = pedir(modelo, max_tokens, prompt)
            break
        except urllib.error.HTTPError as e:
            detalle = e.read().decode(errors="replace")
            try:
                err = json.loads(detalle)["error"]
            except Exception:
                raise RuntimeError(f"llama-server respondió {e.code}: {detalle[:300]}")
            # Los logs y el código se parten en ~2 caracteres por token: si no cabe, recorta y reintenta.
            if err.get("type") != "exceed_context_size_error" or not contenido or intento == 2:
                raise RuntimeError(f"llama-server respondió {e.code}: {err.get('message', detalle[:300])}")
            disponible = err["n_ctx"] - max_tokens - 400
            fraccion = max(0.05, disponible / err["n_prompt_tokens"])
            antes = len(contenido)
            contenido = contenido[: int(antes * fraccion)]
            avisos.append(f"no cabía en el contexto ({err['n_prompt_tokens']} tokens > {err['n_ctx']}): "
                          f"entrada recortada de {antes} a {len(contenido)} caracteres (se leyó solo el principio)")
    texto = (d["choices"][0]["message"].get("content") or "").strip()
    u = d.get("usage", {})
    pie = (f"\n\n---\n[Qwen local {modelo} · {u.get('prompt_tokens', '?')} tokens leídos → {u.get('completion_tokens', '?')} generados · "
           f"{time.time() - t0:.1f} s · resultado de un modelo pequeño: verificar antes de confiar]")
    if avisos:
        pie += "\n[avisos: " + "; ".join(avisos) + "]"
    return texto + pie


def responder(id_, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": id_}
    msg["error" if error else "result"] = error or result
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for linea in sys.stdin:
        linea = linea.strip()
        if not linea:
            continue
        try:
            msg = json.loads(linea)
        except json.JSONDecodeError:
            continue
        metodo, id_ = msg.get("method"), msg.get("id")
        if id_ is None:  # notificaciones (p. ej. notifications/initialized): no se responden
            continue
        if metodo == "initialize":
            responder(id_, {
                "protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "qwen-local", "version": "1.0"},
            })
        elif metodo == "tools/list":
            responder(id_, {"tools": [TOOL]})
        elif metodo == "tools/call":
            p = msg.get("params", {})
            if p.get("name") != "qwen_local":
                responder(id_, error={"code": -32602, "message": "herramienta desconocida"})
                continue
            try:
                texto, es_error = llamar_qwen(p.get("arguments") or {}), False
            except urllib.error.URLError as e:
                texto, es_error = f"No pude conectar con llama-server en 127.0.0.1:8081 ({e}). ¿Está activo? systemctl --user status llama-server", True
            except Exception as e:
                texto, es_error = f"Error: {e}", True
            responder(id_, {"content": [{"type": "text", "text": texto}], "isError": es_error})
        elif metodo == "ping":
            responder(id_, {})
        else:
            responder(id_, error={"code": -32601, "message": f"método no soportado: {metodo}"})


if __name__ == "__main__":
    main()
