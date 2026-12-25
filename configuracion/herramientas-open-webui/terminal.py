"""
title: Terminal
description: Ejecuta comandos en el PC del usuario (instalar, configurar, revisar el sistema). Cada comando requiere su aprobación; sudo pide la contraseña con una ventana de KDE.
version: 1.2
"""

import os
import json
import re
import subprocess
import time
from pathlib import Path

HOME = str(Path.home())
BIN = os.path.join(HOME, ".local/share/open-webui/herramientas/bin")
MAX_SALIDA = 3000      # caracteres devueltos al modelo: el principio y el final (donde suelen estar los errores)
MAX_REPETICIONES = 2   # ejecuciones del MISMO comando en la misma conversación antes de bloquearlo
VENTANA_BUCLE = 600    # segundos: pasado este tiempo, el contador se reinicia

# Historial reciente en un archivo (sobrevive aunque Open WebUI recargue la herramienta):
# "conversación\tcomando normalizado" -> [momentos en que se ejecutó]
HISTORIAL = os.path.join(HOME, ".cache/ia-terminal-historial.json")


def _leer_historial():
    try:
        with open(HISTORIAL) as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_historial(h):
    ahora = time.time()
    h = {k: v for k, v in h.items() if any(ahora - t < VENTANA_BUCLE for t in v)}  # olvida lo viejo
    try:
        os.makedirs(os.path.dirname(HISTORIAL), exist_ok=True)
        with open(HISTORIAL, "w") as f:
            json.dump(h, f)
    except Exception:
        pass
TIEMPO_MAX = 900       # segundos por comando

# Comandos que destruyen el sistema de un golpe. La aprobación del usuario es la protección
# principal; esto solo evita los desastres más obvios por un error del modelo.
PROHIBIDOS = [
    (r"\brm\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rR][a-zA-Z]*\s+(-[a-zA-Z]*\s+)*(/|/\*|~|~/|\$HOME/?|/home/?|/home/\w+/?)(\s|$)", "borrar la raíz o la carpeta personal"),
    (r"\bmkfs(\.\w+)?\b|\bwipefs\b|\bsgdisk\b.*--zap|\bparted\b.*\bmklabel\b", "formatear o reparticionar discos"),
    (r"\bdd\b[^\n]*\bof=/dev/(sd|nvme|vd|hd|mmcblk)", "escribir directamente sobre un disco"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "bomba fork"),
    (r">\s*/dev/(sd|nvme|vd|hd|mmcblk)", "escribir directamente sobre un disco"),
    (r"\bchmod\s+(-R\s+)?[0-7]*\s+/(\s|$)|\bchown\s+-R\s+\S+\s+/(\s|$)", "cambiar permisos de todo el sistema"),
]


class Tools:
    def __init__(self):
        pass

    async def ejecutar_comando(self, comando: str, motivo: str, __event_call__=None, __metadata__=None) -> str:
        """
        Ejecuta un comando de bash en el PC del usuario (CachyOS/Arch Linux, KDE). Úsalo para instalar programas, configurar o revisar el sistema.
        El usuario verá el comando y debe aprobarlo antes de que se ejecute. Ejecuta UN paso por llamada y revisa el resultado antes del siguiente.
        No hay terminal interactiva: los comandos no pueden pedir confirmaciones. Usa siempre --noconfirm con pacman, paru o yay, y -y con flatpak.
        Para tareas de administrador usa sudo normalmente (por ejemplo: sudo pacman -S --noconfirm paquete); al usuario le aparecerá una ventana de KDE para escribir su contraseña.
        Para programas de Flathub prefiere: flatpak install -y --user flathub ID (no necesita sudo).
        :param comando: El comando exacto de bash a ejecutar.
        :param motivo: Una frase breve en español explicando para qué sirve este comando.
        """
        comando = (comando or "").strip()
        if not comando:
            return "Error: comando vacío."
        for patron, que in PROHIBIDOS:
            if re.search(patron, comando):
                return f"BLOQUEADO: este comando podría {que}. No se ejecutó. Explícale al usuario qué querías hacer y pídele que lo haga él mismo si de verdad es necesario."

        # Detector de bucles: los modelos pequeños repiten el mismo comando cuando olvidan que ya falló.
        chat = (__metadata__ or {}).get("chat_id") or "sin-chat"
        clave = chat + "\t" + " ".join(comando.split())
        ahora = time.time()
        historial = _leer_historial()
        recientes = [t for t in historial.get(clave, []) if ahora - t < VENTANA_BUCLE]
        if len(recientes) >= MAX_REPETICIONES:
            return (f"BUCLE DETECTADO: ya ejecutaste exactamente este comando {len(recientes)} veces en los últimos minutos. "
                    "No se ejecutó de nuevo. NO lo reintentes ni con cambios mínimos. Detente y explícale al usuario: "
                    "1) qué intentabas, 2) qué error o resultado obtuviste, 3) qué crees que falla, y pregúntale cómo seguir "
                    "o propón un enfoque realmente distinto.")

        if __event_call__ is None:
            return "No se ejecutó: no hay forma de pedir la aprobación del usuario en esta sesión."
        usa_sudo = bool(re.search(r"\bsudo\b|\b(paru|yay)\b", comando))
        aviso = "\n\n⚠️ **Usa permisos de administrador**: después te aparecerá una ventana de KDE pidiendo tu contraseña." if usa_sudo else ""
        try:
            ok = await __event_call__({
                "type": "confirmation",
                "data": {
                    "title": "¿Ejecutar este comando?",
                    "message": f"**Motivo:** {motivo}\n\n```bash\n{comando}\n```{aviso}\n\nApruébalo solo si entiendes qué hace.",
                },
            })
        except Exception:
            ok = False
        if ok is not True:
            return "El usuario NO aprobó el comando; no se ejecutó nada. No lo reintentes; pregúntale qué prefiere."

        entorno = dict(os.environ)
        # Open WebUI arranca antes que el escritorio: tomar ahora dónde está la pantalla (para kdialog y programas con ventana).
        try:
            for linea in subprocess.run(["systemctl", "--user", "show-environment"], capture_output=True, text=True, timeout=5).stdout.splitlines():
                var, _, valor = linea.partition("=")
                if var in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY") and valor:
                    entorno[var] = valor
        except Exception:
            pass
        entorno.update({
            "PATH": BIN + ":" + entorno.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "SUDO_ASKPASS": os.path.join(BIN, "askpass-kde"),
            "IA_COMANDO": comando[:500],
            "LANG": entorno.get("LANG", "es_ES.UTF-8"),
            "PAGER": "cat", "SYSTEMD_PAGER": "", "GIT_PAGER": "cat",
        })
        historial = _leer_historial()
        historial[clave] = [t for t in historial.get(clave, []) if ahora - t < VENTANA_BUCLE] + [ahora]
        _guardar_historial(historial)
        try:
            r = subprocess.run(
                ["bash", "-lc", comando], cwd=HOME, env=entorno, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=TIEMPO_MAX,
            )
            salida = (r.stdout or "") + (("\n[stderr]\n" + r.stderr) if r.stderr.strip() else "")
            codigo = r.returncode
        except subprocess.TimeoutExpired as e:
            salida = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return f"Tiempo agotado ({TIEMPO_MAX} s): el comando se detuvo. Salida parcial:\n{salida[-MAX_SALIDA:]}"
        if len(salida) > MAX_SALIDA:
            inicio, fin = salida[:MAX_SALIDA // 3], salida[-(MAX_SALIDA * 2 // 3):]
            salida = (f"{inicio}\n[... se omitieron {len(salida) - len(inicio) - len(fin)} caracteres del medio. "
                      f"Si necesitas una parte concreta, filtra con grep, head o tail ...]\n{fin}")
        estado = "terminó bien" if codigo == 0 else f"FALLÓ (código de salida {codigo})"
        if codigo != 0 and ("a password is required" in salida or "no askpass program" in salida
                            or "se requiere una contraseña" in salida or "incorrect password" in salida):
            estado += " — sudo no obtuvo la contraseña (el usuario canceló la ventana o no apareció)"
        return f"El comando {estado}.\n\nSalida:\n{salida.strip() or '(sin salida)'}"
