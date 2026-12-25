"""Velocidad de un servidor OpenAI-compatible: lectura (prompt → primer token) y escritura (tokens/s después).
Uso: python -I bench.py URL_BASE MODELO SALIDA.json     p. ej. http://127.0.0.1:8082/v1 qwen4-35b-a3b-colibri out.json
"""
import json, sys, time, urllib.request

BASE, MODELO, SALIDA = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
REGISTRO = "~/Proyectos/pruebas-ia-local/REGISTRO.md"

PRUEBAS = [
    ("calentar", "Di hola en una frase.", 30),
    ("explicar-1", "Explica en unas 250 palabras qué es la fotosíntesis, para bachillerato.", 300),
    ("explicar-2", "Explica en unas 250 palabras cómo funciona una vacuna, para bachillerato.", 300),
    ("codigo", "Escribe en Python una función que diga si un número es primo, con comentarios y 3 ejemplos de uso.", 300),
    # Lectura: ~1800 tokens de texto real en español (el inicio del REGISTRO) y una respuesta corta.
    ("leer-doc", "Resume en 3 frases este texto:\n\n" + open(REGISTRO, encoding="utf-8").read()[:6000], 120),
]


def una(nombre, prompt, max_tokens):
    cuerpo = {"model": MODELO, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
              "stream": True, "stream_options": {"include_usage": True}}
    req = urllib.request.Request(BASE + "/chat/completions", json.dumps(cuerpo).encode(),
                                 {"Content-Type": "application/json"})
    t0 = time.time(); t_primero = None; trozos = 0; uso = {}; texto = []
    with urllib.request.urlopen(req, timeout=900) as r:
        for linea in r:
            linea = linea.decode().strip()
            if not linea.startswith("data:") or linea == "data: [DONE]":
                continue
            d = json.loads(linea[5:])
            if d.get("usage"):
                uso = d["usage"]
            for ch in d.get("choices", []):
                c = (ch.get("delta") or {}).get("content")
                if c:
                    if t_primero is None:
                        t_primero = time.time()
                    trozos += 1; texto.append(c)
    t_fin = time.time()
    gen = uso.get("completion_tokens") or trozos
    pro = uso.get("prompt_tokens")
    t_leer = (t_primero or t_fin) - t0
    res = {"prueba": nombre, "prompt_tokens": pro, "tokens": gen, "s_hasta_1er_token": round(t_leer, 2),
           "lectura_tok_s": round(pro / t_leer, 1) if pro and t_leer > 0 else None,
           "escritura_tok_s": round((gen - 1) / (t_fin - t_primero), 1) if t_primero and gen > 1 and t_fin > t_primero else None,
           "texto": "".join(texto)}
    print(f"{nombre:11} prompt={pro} gen={gen} · 1er token {res['s_hasta_1er_token']} s · "
          f"lee {res['lectura_tok_s']} tok/s · escribe {res['escritura_tok_s']} tok/s", flush=True)
    return res


json.dump([una(*p) for p in PRUEBAS], open(SALIDA, "w"), ensure_ascii=False, indent=2)
