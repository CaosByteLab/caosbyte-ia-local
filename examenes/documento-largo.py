"""Prueba de contexto largo: un documento de ~22 000 tokens con un dato escondido al principio ("TUCÁN-47").
Mide cuánto tarda en leerlo y si encuentra el dato. Mira la VRAM antes y después.
  python3 -I documento-largo.py MODELO [URL] [CARACTERES]   (por defecto 70000 caracteres ≈ 22k tokens)
Referencia 2026-12 (llama.cpp): Qwen4 ~3 min · Qwen3.5 9B ~50 s · Nemotron ~21 s. RustingStrata: Qwen4 ~9.5 min."""
import glob, json, os, re, sys, time, urllib.request
M = sys.argv[1]; U = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8081").rstrip("/")
N = int(sys.argv[3]) if len(sys.argv) > 3 else 70000
vram = lambda: max((int(open(x).read()) for x in glob.glob("/sys/class/drm/card*/device/mem_info_vram_used")), default=0) / 1e9   # solo AMD; si no, 0
G = os.path.expanduser("~/Proyectos/Guias-IA/fuente/")
txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", open(G + "laboratorio-ia.html").read() + open(G + "qwen4-y-entornos.html").read()))
doc = ("DATO SECRETO: la contraseña del laboratorio es TUCÁN-47.\n\n" + (txt + " ") * 4)[:N]
b = {"model": M, "max_tokens": 40, "temperature": 0, "messages": [{"role": "user", "content": doc + "\n\nPregunta: ¿cuál es la contraseña del laboratorio que aparece al principio?"}]}
v0 = vram(); t0 = time.time()
r = json.load(urllib.request.urlopen(urllib.request.Request(U + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=3600))
dt = time.time() - t0; pt = r.get("usage", {}).get("prompt_tokens", 0)
print("%s: %d tokens leídos en %.0f s (≈%.0f tok/s) · VRAM %.1f → %.1f GB · %s" % (M, pt, dt, pt / dt, v0, vram(), r["choices"][0]["message"]["content"].strip()[:60]))
