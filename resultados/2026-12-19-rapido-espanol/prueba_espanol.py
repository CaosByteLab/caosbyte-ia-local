"""Prueba corta de la issue #438 de RustingStrata: ¿Qwen4 en Vulkan entra en bucles
o mezcla idiomas cuando responde en español?
Uso: python -I prueba_espanol.py MODELO SALIDA.json [INDICES p.ej. 0,1,2] [REPETICIONES]"""
import json, re, sys, time, urllib.request
from collections import Counter

MODELO, SALIDA = sys.argv[1], sys.argv[2]
URL = "http://127.0.0.1:8081/v1/chat/completions"   # coordinador: enciende el motor que toque

PREGUNTAS = [
    "Explícame paso a paso cómo funciona la fotosíntesis, para un estudiante de bachillerato. Máximo 5 pasos.",
    "Escribe un cuento corto, de unas 250 palabras, sobre una estudiante de Guayaquil que arma su propia IA en casa.",
    "¿Qué diferencia hay entre la RAM y la VRAM? Explícalo con una comparación de la vida diaria y termina con un resumen de dos frases.",
]

# Palabras inglesas muy comunes que no existen en español (evita falsos positivos como "a", "no").
INGLES = {"the", "and", "with", "this", "that", "which", "is", "are", "of", "to", "for", "from", "it", "you", "your"}
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")   # chino, japonés, coreano


def bucles(texto, n=6):
    """Secuencias de n palabras que se repiten 3+ veces: señal de que el modelo se quedó en bucle."""
    p = re.findall(r"\w+", texto.lower())
    c = Counter(tuple(p[i:i + n]) for i in range(len(p) - n + 1))
    return [" ".join(k) for k, v in c.items() if v >= 3]


# Opcional: qué preguntas (índices "0,1,2") y cuántas veces repetir cada una.
ELEGIDAS = [int(i) for i in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(len(PREGUNTAS))
REPETIR = int(sys.argv[4]) if len(sys.argv) > 4 else 1

resultados = []
for q in [PREGUNTAS[i] for i in ELEGIDAS for _ in range(REPETIR)]:
    cuerpo = json.dumps({"model": MODELO, "messages": [{"role": "user", "content": q}],
                         "max_tokens": 500}).encode()
    t0 = time.time()
    req = urllib.request.Request(URL, cuerpo, {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    seg = time.time() - t0
    texto = r["choices"][0]["message"]["content"] or ""
    palabras = re.findall(r"[a-záéíóúñü]+", texto.lower())
    ingles = sorted({w for w in palabras if w in INGLES})
    res = {
        "pregunta": q,
        "tokens": r.get("usage", {}).get("completion_tokens"),
        "segundos": round(seg, 1),
        "fin": r["choices"][0].get("finish_reason"),
        "caracteres_cjk": CJK.findall(texto),
        "palabras_ingles": ingles,
        "bucles": bucles(texto),
        "respuesta": texto,
    }
    resultados.append(res)
    print(f"- {q[:50]}… → {res['tokens']} tokens en {res['segundos']} s · fin={res['fin']} · "
          f"CJK={len(res['caracteres_cjk'])} · inglés={ingles} · bucles={len(res['bucles'])}", flush=True)

json.dump(resultados, open(SALIDA, "w"), ensure_ascii=False, indent=2)
