"""
title: Mi PC
description: Maneja archivos y carpetas en la carpeta personal: crear, listar, leer, escribir, mover, copiar, buscar, abrir y enviar a la papelera.
version: 1.0
"""

import os
import shutil
import subprocess
from pathlib import Path

HOME = Path.home().resolve()
# Carpetas ocultas que nunca se leen ni se modifican
PROHIBIDAS = {".ssh", ".gnupg", ".password-store", ".pki", ".config"}
MAX_LEER = 8000  # caracteres; el modelo tiene ~8k tokens de contexto


def _componente_sin_mayusculas(padre: Path, nombre: str) -> str:
    """Si 'documentos' no existe pero 'Documentos' sí, usa el nombre real."""
    if (padre / nombre).exists() or not padre.is_dir():
        return nombre
    bajo = nombre.lower()
    for hijo in padre.iterdir():
        if hijo.name.lower() == bajo:
            return hijo.name
    return nombre


def _ruta(texto: str) -> Path:
    r = (texto or "").strip().strip("\"'")
    if r.startswith("~"):
        r = r[1:].lstrip("/")
    p = Path(r)
    if p.is_absolute():
        try:
            p = p.relative_to(HOME)
        except ValueError:
            raise PermissionError(f"Solo puedo trabajar dentro de {HOME}.")
    actual = HOME
    for parte in Path(os.path.normpath(str(p))).parts:
        if parte in ("", "."):
            continue
        if parte == "..":
            raise PermissionError("No puedo salir de la carpeta personal.")
        actual = actual / _componente_sin_mayusculas(actual, parte)
    real = actual.resolve()
    if real != HOME and HOME not in real.parents:
        raise PermissionError(f"Solo puedo trabajar dentro de {HOME}.")
    rel = real.relative_to(HOME).parts
    if rel and rel[0] in PROHIBIDAS:
        raise PermissionError("Esa carpeta es privada y no la toco.")
    return actual


def _modificable(p: Path) -> None:
    rel = p.resolve().relative_to(HOME).parts
    if not rel:
        raise PermissionError("No puedo modificar la carpeta personal en sí.")
    if any(x.startswith(".") for x in rel):
        raise PermissionError(
            "No modifico carpetas ni archivos ocultos (configuración del sistema)."
        )


async def _confirmar(event_call, titulo: str, mensaje: str) -> bool:
    """Muestra un diálogo Sí/No en Open WebUI. Sin diálogo disponible → no se hace."""
    if event_call is None:
        return False
    try:
        r = await event_call(
            {"type": "confirmation", "data": {"title": titulo, "message": mensaje}}
        )
    except Exception:
        return False
    return r is True


NEGADO = "El usuario NO autorizó la acción; no se hizo nada. No lo reintentes salvo que lo pida."


def _corta(p: Path) -> str:
    try:
        return "~/" + str(p.resolve().relative_to(HOME))
    except ValueError:
        return str(p)


class Tools:
    def __init__(self):
        pass

    def crear_carpeta(self, ruta: str) -> str:
        """
        Crea una carpeta (y las intermedias que falten) dentro de la carpeta personal.
        :param ruta: Ruta relativa a la carpeta personal, por ejemplo "Documentos/prueba 1". Carpetas habituales: Documentos, Descargas, Escritorio, Imágenes, Música, Vídeos.
        """
        try:
            p = _ruta(ruta)
            _modificable(p)
            if p.exists():
                return f"Ya existe: {_corta(p)}"
            p.mkdir(parents=True)
            return f"Carpeta creada: {_corta(p)}"
        except Exception as e:
            return f"Error: {e}"

    def listar_carpeta(self, ruta: str = "") -> str:
        """
        Muestra el contenido de una carpeta. Las carpetas terminan en "/".
        :param ruta: Ruta relativa a la carpeta personal, por ejemplo "Descargas". Vacío = carpeta personal.
        """
        try:
            p = _ruta(ruta)
            if not p.is_dir():
                return f"No es una carpeta o no existe: {_corta(p)}"
            items = sorted(
                (x for x in p.iterdir() if not x.name.startswith(".")),
                key=lambda x: (not x.is_dir(), x.name.lower()),
            )
            if not items:
                return f"{_corta(p)} está vacía."
            lineas = []
            for x in items[:200]:
                if x.is_dir():
                    lineas.append(f"{x.name}/")
                else:
                    kb = x.stat().st_size / 1024
                    lineas.append(f"{x.name}  ({kb:,.0f} KB)")
            extra = f"\n... y {len(items) - 200} más" if len(items) > 200 else ""
            return f"Contenido de {_corta(p)}:\n" + "\n".join(lineas) + extra
        except Exception as e:
            return f"Error: {e}"

    def leer_archivo(self, ruta: str) -> str:
        """
        Lee un archivo de texto (txt, md, código, csv...) y devuelve su contenido.
        :param ruta: Ruta relativa a la carpeta personal, por ejemplo "Documentos/notas.txt".
        """
        try:
            p = _ruta(ruta)
            if not p.is_file():
                return f"No existe el archivo: {_corta(p)}"
            datos = p.read_bytes()[: MAX_LEER * 4]
            if b"\x00" in datos[:4096]:
                return "Es un archivo binario (imagen, PDF, ejecutable...); no puedo leerlo como texto."
            texto = datos.decode("utf-8", errors="replace")
            if len(texto) > MAX_LEER:
                texto = texto[:MAX_LEER] + "\n[... archivo recortado, es demasiado largo ...]"
            return texto
        except Exception as e:
            return f"Error: {e}"

    async def escribir_archivo(
        self, ruta: str, contenido: str, sobrescribir: bool = False, __event_call__=None
    ) -> str:
        """
        Crea un archivo de texto con el contenido indicado.
        :param ruta: Ruta relativa a la carpeta personal, por ejemplo "Documentos/notas.txt".
        :param contenido: Texto que se guardará en el archivo.
        :param sobrescribir: true solo si el usuario pidió expresamente reemplazar un archivo existente.
        """
        try:
            p = _ruta(ruta)
            _modificable(p)
            if p.exists() and not sobrescribir:
                return f"Ya existe {_corta(p)}. Pregunta al usuario si quiere reemplazarlo."
            if p.exists() and not await _confirmar(
                __event_call__, "¿Reemplazar archivo?",
                f"Qwen quiere **reemplazar** el contenido de `{_corta(p)}`. El contenido actual se perderá.",
            ):
                return NEGADO
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(contenido, encoding="utf-8")
            return f"Archivo guardado: {_corta(p)} ({len(contenido)} caracteres)"
        except Exception as e:
            return f"Error: {e}"

    async def mover_o_renombrar(
        self, origen: str, destino: str, __event_call__=None
    ) -> str:
        """
        Mueve o renombra un archivo o carpeta. No reemplaza si el destino ya existe.
        :param origen: Ruta actual, relativa a la carpeta personal.
        :param destino: Nueva ruta, relativa a la carpeta personal. Si es una carpeta existente, se mueve dentro de ella.
        """
        try:
            o, d = _ruta(origen), _ruta(destino)
            _modificable(o)
            _modificable(d)
            if not o.exists():
                return f"No existe: {_corta(o)}"
            if d.is_dir():
                d = d / o.name
            if d.exists():
                return f"Ya existe {_corta(d)}; no lo reemplazo."
            if not await _confirmar(
                __event_call__, "¿Mover / renombrar?",
                f"Qwen quiere mover `{_corta(o)}` → `{_corta(d)}`.",
            ):
                return NEGADO
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(o), str(d))
            return f"Movido: {_corta(o)} → {_corta(d)}"
        except Exception as e:
            return f"Error: {e}"

    def copiar(self, origen: str, destino: str) -> str:
        """
        Copia un archivo o carpeta. No reemplaza si el destino ya existe.
        :param origen: Ruta a copiar, relativa a la carpeta personal.
        :param destino: Ruta de la copia, relativa a la carpeta personal. Si es una carpeta existente, se copia dentro de ella.
        """
        try:
            o, d = _ruta(origen), _ruta(destino)
            _modificable(d)
            if not o.exists():
                return f"No existe: {_corta(o)}"
            if d.is_dir():
                d = d / o.name
            if d.exists():
                return f"Ya existe {_corta(d)}; no lo reemplazo."
            d.parent.mkdir(parents=True, exist_ok=True)
            if o.is_dir():
                shutil.copytree(o, d)
            else:
                shutil.copy2(o, d)
            return f"Copiado: {_corta(o)} → {_corta(d)}"
        except Exception as e:
            return f"Error: {e}"

    async def enviar_a_papelera(self, ruta: str, __event_call__=None) -> str:
        """
        Envía un archivo o carpeta a la papelera (se puede recuperar). Nunca borra definitivamente.
        :param ruta: Ruta relativa a la carpeta personal.
        """
        try:
            p = _ruta(ruta)
            _modificable(p)
            if not p.exists():
                return f"No existe: {_corta(p)}"
            if not await _confirmar(
                __event_call__, "¿Enviar a la papelera?",
                f"Qwen quiere enviar `{_corta(p)}` a la papelera (se puede recuperar desde Dolphin).",
            ):
                return NEGADO
            r = subprocess.run(
                ["gio", "trash", str(p)], capture_output=True, text=True, timeout=30
            )
            if r.returncode != 0:
                return f"Error al enviar a la papelera: {r.stderr.strip()}"
            return f"Enviado a la papelera: {_corta(p)}"
        except Exception as e:
            return f"Error: {e}"

    def buscar(self, nombre: str, carpeta: str = "") -> str:
        """
        Busca archivos o carpetas cuyo nombre contenga un texto (sin distinguir mayúsculas).
        :param nombre: Texto a buscar en el nombre, por ejemplo "factura" o ".pdf".
        :param carpeta: Carpeta donde buscar, relativa a la carpeta personal. Vacío = toda la carpeta personal.
        """
        try:
            base = _ruta(carpeta)
            if not base.is_dir():
                return f"No es una carpeta: {_corta(base)}"
            aguja = nombre.lower().strip()
            res = []
            for raiz, dirs, archivos in os.walk(base):
                dirs[:] = [x for x in dirs if not x.startswith(".")]
                for n in dirs + archivos:
                    if aguja in n.lower():
                        res.append(_corta(Path(raiz) / n) + ("/" if n in dirs else ""))
                        if len(res) >= 50:
                            return "Primeros 50 resultados:\n" + "\n".join(res)
            return "\n".join(res) if res else f"No encontré nada con «{nombre}»."
        except Exception as e:
            return f"Error: {e}"

    def abrir(self, ruta: str) -> str:
        """
        Abre un archivo o carpeta en el escritorio con su aplicación predeterminada (por ejemplo, una carpeta en Dolphin o un PDF en el visor).
        :param ruta: Ruta relativa a la carpeta personal.
        """
        try:
            p = _ruta(ruta)
            if not p.exists():
                return f"No existe: {_corta(p)}"
            subprocess.Popen(
                ["xdg-open", str(p)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return f"Abierto: {_corta(p)}"
        except Exception as e:
            return f"Error: {e}"
