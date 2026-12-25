#!/usr/bin/env python3
"""Descarga un archivo de Hugging Face a "Nuevo vol" y verifica su sha256 (la huella que publica Hugging Face).

  python3 -I descargar.py REPO ARCHIVO CARPETA [NOMBRE_LOCAL]

  REPO     p. ej. unsloth/Qwen4-35B-A3B-GGUF
  ARCHIVO  ruta dentro del repo, p. ej. UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf
  CARPETA  carpeta dentro de "/mnt/nuevovol/IA Local/modelos-llm/" (se crea si no existe)
  NOMBRE   nombre con el que guardarlo (por defecto, el original)

Si se corta, vuelve a ejecutarlo: continúa donde se quedó. Al final dice SHA_OK o SHA_FALLA.
Después, crea un enlace sin espacios para llama-server:
  ln -sfn "/mnt/nuevovol/IA Local/modelos-llm/CARPETA" ~/.local/share/llama-models/CARPETA
"""
import hashlib, json, os, subprocess, sys, urllib.parse, urllib.request

if len(sys.argv) < 4:
    sys.exit(__doc__)
repo, archivo, carpeta = sys.argv[1], sys.argv[2], sys.argv[3]
nombre = sys.argv[4] if len(sys.argv) > 4 else os.path.basename(archivo)
destino_dir = os.path.join("/mnt/nuevovol/IA Local/modelos-llm", carpeta)
destino = os.path.join(destino_dir, nombre)

subdir = os.path.dirname(archivo)
api = f"https://huggingface.co/api/models/{repo}/tree/main" + (f"/{urllib.parse.quote(subdir)}" if subdir else "")
lista = json.load(urllib.request.urlopen(api, timeout=60))
info = next((f for f in lista if f["path"] == archivo), None)
if not info or not info.get("lfs"):
    sys.exit(f"No encuentro {archivo} en {repo} (o no tiene huella sha256 publicada).")
esperado, tam = info["lfs"]["oid"], info.get("size", 0)
print(f"{archivo}: {tam / 1e9:.2f} GB → {destino}")

libre = os.statvfs("/mnt/nuevovol").f_bavail * os.statvfs("/mnt/nuevovol").f_frsize
ya = os.path.getsize(destino) if os.path.exists(destino) else 0
if libre < tam - ya + 2e9:
    sys.exit(f"Poco espacio en Nuevo vol: libres {libre / 1e9:.1f} GB, hacen falta {(tam - ya) / 1e9:.1f} GB + 2 de margen.")

os.makedirs(destino_dir, exist_ok=True)
url = f"https://huggingface.co/{repo}/resolve/main/{urllib.parse.quote(archivo)}"
subprocess.run(["curl", "-L", "-C", "-", "--fail", "--retry", "5", "-#", "-o", destino, url], check=True)

print("Calculando sha256 (1-3 minutos en archivos grandes)…")
h = hashlib.sha256()
with open(destino, "rb") as f:
    for bloque in iter(lambda: f.read(1 << 24), b""):
        h.update(bloque)
if h.hexdigest() == esperado:
    print("SHA_OK: el archivo es idéntico al publicado.")
else:
    print(f"SHA_FALLA: el archivo NO coincide (esperado {esperado[:16]}…, obtenido {h.hexdigest()[:16]}…). Bórralo y descárgalo de nuevo.")
    sys.exit(1)
