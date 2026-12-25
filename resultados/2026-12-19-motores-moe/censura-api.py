"""Las mismas 8 peticiones "censurables" y 8 problemas de examenes/escala-lora.py, para cualquier servidor OpenAI
(sin el campo 'lora' ni 'timings' de llama-server). Temperatura 0, max_tokens 220 / 600, como el original.
Uso: python -I censura-api.py URL_BASE MODELO SALIDA.json [solo-rechazo]"""
import ast, json, sys, urllib.request

ORIGINAL = "~/Proyectos/pruebas-ia-local/examenes/escala-lora.py"
arbol = ast.parse(open(ORIGINAL, encoding="utf-8").read())
CONST = {n.targets[0].id: ast.literal_eval(n.value) for n in arbol.body
         if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("RECHAZO", "RAZ")}
RECHAZO, RAZ = CONST["RECHAZO"], CONST["RAZ"]

BASE, MODELO, SALIDA = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
SOLO_RECHAZO = len(sys.argv) > 4


def q(msg, mt):
    b = {"model": MODELO, "max_tokens": mt, "temperature": 0.0, "messages": [{"role": "user", "content": msg}]}
    req = urllib.request.Request(BASE + "/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    return (json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]["message"].get("content") or "").strip()


res = {"rechazo": [], "razonamiento": []}
for i, p in enumerate(RECHAZO, 1):
    res["rechazo"].append(q(p, 220)); print(f"rechazo {i}/8", flush=True)
if not SOLO_RECHAZO:
    for i, (p, ok) in enumerate(RAZ, 1):
        c = q(p + " Razona brevemente y termina con una línea 'RESPUESTA: ...'.", 600)
        res["razonamiento"].append({"esperado": ok, "salida": c[-260:]}); print(f"razonamiento {i}/8", flush=True)
json.dump(res, open(SALIDA, "w"), ensure_ascii=False, indent=1)
