"""Velocidad de generación con 2 textos fijos de 350 tokens (temperatura 0).
  python3 -I velocidad.py MODELO [URL]      (URL por defecto: http://127.0.0.1:8081)
Referencia 2026-12: Qwen4 normal ~15 tok/s · qwen4-rapido ~22 · Qwen3.5 9B ~40 · Nemotron ~58."""
import json, sys, time, urllib.request
M = sys.argv[1]; U = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8081").rstrip("/") + "/v1/chat/completions"
P = ["Explica qué es la fotosíntesis, sus dos fases y por qué es importante para la vida en la Tierra.",
     "Escribe una función en Python que reciba una lista de números y devuelva un diccionario con la media, la mediana y la moda, con comentarios."]
for p in P:
    b = {"model": M, "max_tokens": 350, "temperature": 0, "messages": [{"role": "user", "content": p}]}
    t0 = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(U, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=900)); dt = time.time() - t0
    t = r.get("timings", {}); gen = r.get("usage", {}).get("completion_tokens", 0)
    extra = ""
    if "draft_n" in t:
        extra = " · MTP aceptados %d/%d" % (t["draft_n_accepted"], t["draft_n"])
    print("  %-12s %3d tok · %.1f tok/s (%.0f s en total)%s" % (p[:12], gen, t.get("predicted_per_second") or gen / dt, dt, extra))
