#!/usr/bin/env python3
"""ia-coordinador — punto de entrada único (127.0.0.1:8081) para la IA local.

Reparte las peticiones entre dos motores y garantiza que solo uno use la VRAM a la vez:
  - llama-server (127.0.0.1:8085): todos los modelos de modelos.ini.
  - PolyStrata (127.0.0.1:8083, servicio polystrata): solo "qwen4-rapido"
    (Qwen4 Heretic por ROCm, sin LoRA: escribe ~2 veces más rápido que llama.cpp y lee igual).
    Hasta el 2026-12-19 este puesto era de RustingStrata (servicio rustingstrata, desactivado; copia
    del coordinador anterior en ia-coordinador.bak-2026-12-19).

Antes de usar PolyStrata descarga el modelo de llama-server; antes de usar llama-server apaga PolyStrata.
Open WebUI, qwen, Continue y qwen_local no cambian nada: siguen hablando con el 8081.
"""
import http.client
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LLAMA = ("127.0.0.1", 8085)
STRATA = ("127.0.0.1", 8083)
RAPIDO = "qwen4-rapido"
SERVICIO = "polystrata"  # antes "rustingstrata"; cambiar aquí para volver atrás
CANDADO = threading.Lock()  # un cambio de motor a la vez
CHAT = ("/v1/chat/completions", "/chat/completions", "/v1/completions", "/completions", "/v1/messages")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def pedir(destino, metodo, ruta, cuerpo=None, timeout=10):
    c = http.client.HTTPConnection(*destino, timeout=timeout)
    c.request(metodo, ruta, body=cuerpo, headers={"Content-Type": "application/json"} if cuerpo else {})
    r = c.getresponse()
    datos = r.read()
    c.close()
    return r.status, datos


def strata_activo():
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", SERVICIO]).returncode == 0


def preparar_strata():
    """Libera la VRAM de llama-server y enciende el motor de qwen4-rapido (SERVICIO) si hace falta."""
    try:
        _, datos = pedir(LLAMA, "GET", "/models")
        for m in json.loads(datos).get("data", []):
            if (m.get("status") or {}).get("value") not in (None, "unloaded"):
                pedir(LLAMA, "POST", "/models/unload", json.dumps({"model": m["id"]}).encode())
                log("llama-server: descargado", m["id"])
    except Exception as e:
        log("aviso: no pude consultar llama-server:", e)
    if not strata_activo():
        log(f"encendiendo {SERVICIO}…")
        subprocess.run(["systemctl", "--user", "start", SERVICIO])
    for _ in range(240):  # hasta 4 minutos: arranque + carga del modelo
        try:
            if pedir(STRATA, "GET", "/v1/models", timeout=3)[0] == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError(f"{SERVICIO} no respondió a tiempo")


def preparar_llama():
    if strata_activo():
        log(f"apagando {SERVICIO} para liberar la VRAM")
        subprocess.run(["systemctl", "--user", "stop", SERVICIO])
        time.sleep(2)


class Coordinador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # respuesta delimitada por cierre: permite reenviar en directo (streaming)

    def log_message(self, *a):
        pass

    def _cuerpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else None

    def _reenviar(self, destino, cuerpo, modelos_extra=False):
        cabeceras = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "authorization", "accept", "x-api-key", "anthropic-version")}
        c = http.client.HTTPConnection(*destino, timeout=1800)
        c.request(self.command, self.path, body=cuerpo, headers=cabeceras)
        r = c.getresponse()
        if modelos_extra:  # lista de modelos: añadir qwen4-rapido
            datos = r.read()
            try:
                j = json.loads(datos)
                extra = {"id": RAPIDO, "object": "model", "owned_by": SERVICIO, "created": 0,
                         "status": {"value": "loaded" if strata_activo() else "unloaded"}}
                if isinstance(j.get("data"), list) and not any(m.get("id") == RAPIDO for m in j["data"]):
                    j["data"].append(extra)
                datos = json.dumps(j).encode()
            except Exception:
                pass
            self.send_response(r.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
            return
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "content-length", "connection", "keep-alive"):
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        while True:
            trozo = r.read1(65536)
            if not trozo:
                break
            self.wfile.write(trozo)
            self.wfile.flush()
        c.close()

    def _atender(self):
        cuerpo = self._cuerpo() if self.command in ("POST", "PUT", "PATCH") else None
        ruta = self.path.split("?")[0]
        destino = LLAMA
        try:
            modelo = json.loads(cuerpo).get("model") if (cuerpo and ruta in CHAT) else None
        except Exception:
            modelo = None
        try:
            if ruta in CHAT and modelo == RAPIDO:
                with CANDADO:
                    preparar_strata()
                destino = STRATA
            elif ruta in CHAT or (ruta == "/models/load"):
                with CANDADO:
                    preparar_llama()
            self._reenviar(destino, cuerpo, modelos_extra=(self.command == "GET" and ruta in ("/v1/models", "/models")))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            log("error:", e)
            try:
                msg = json.dumps({"error": {"message": f"ia-coordinador: {e}", "type": "coordinador"}}).encode()
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
            except Exception:
                pass

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _atender


if __name__ == "__main__":
    log(f"ia-coordinador escuchando en 127.0.0.1:8081 → llama-server :8085 · {SERVICIO} :8083 (qwen4-rapido)")
    ThreadingHTTPServer(("127.0.0.1", 8081), Coordinador).serve_forever()
