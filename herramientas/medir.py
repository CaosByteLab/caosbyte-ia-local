"""Mide un servidor de IA local compatible con OpenAI (llama.cpp, Ollama, PolyStrata, LM Studio…).

Son las preguntas de la prueba del 19-dic (resultados/2026-12-19-motores-moe): una para calentar, que no se cuenta;
dos de explicar, una de programar y un texto largo para leer. La velocidad de escribir se cuenta desde el primer token.
"""
import argparse, glob, json, os, platform, random, re, subprocess, sys, time, urllib.error, urllib.request

ap = argparse.ArgumentParser(description="Mide la velocidad de tu IA local. No envía nada fuera de tu PC.")
ap.add_argument("--url", help="dirección del servidor (si no, se busca uno)")
ap.add_argument("--modelo", help="nombre del modelo (si no, el que esté cargado)")
ap.add_argument("--json", metavar="ARCHIVO", help="guardar también los datos crudos")
A = ap.parse_args()
PUERTOS = {8090: "instalar.sh", 8081: "coordinador", 8085: "llama-server", 8080: "llama-server", 11434: "Ollama", 1234: "LM Studio", 8083: "PolyStrata"}


def pide(url, cuerpo=None, espera=900):
    d = json.dumps(cuerpo).encode() if cuerpo else None
    return urllib.request.urlopen(urllib.request.Request(url, d, {"Content-Type": "application/json"}), timeout=espera)


def modelos(base):
    try: return json.load(pide(base + "/v1/models", espera=3)).get("data")
    except (OSError, ValueError, AttributeError): return None


if A.url:
    base = re.sub(r"/v1/?$", "", A.url.rstrip("/")); hay = modelos(base)
else:
    base, hay = next(((b, m) for p in PUERTOS if (m := modelos(b := f"http://127.0.0.1:{p}"))), (None, None))
if not hay:
    sys.exit("No encuentro ningún servidor de IA encendido. Arranca el tuyo o di dónde está con --url http://127.0.0.1:PUERTO")
nombres = [m["id"] for m in hay]
cargados = [m["id"] for m in hay if isinstance(m.get("status"), dict) and m["status"].get("value") == "loaded"]
modelo = A.modelo or (nombres[0] if len(nombres) == 1 else cargados[0] if len(cargados) == 1 else None)
if not modelo:
    sys.exit("Hay varios modelos. Elige uno con --modelo:\n  " + "\n  ".join(nombres))
if modelo not in nombres:
    sys.exit(f"El servidor no tiene «{modelo}». Tiene:\n  " + "\n  ".join(nombres))

# ---- tu PC: solo lo que hace falta para comparar (ni usuario, ni nombre del equipo, ni números de serie)
def lee(ruta):
    try: return open(ruta, encoding="utf-8", errors="ignore").read()
    except OSError: return ""
def orden(*o):
    try: return subprocess.run(o, capture_output=True, text=True, timeout=10, env={**os.environ, "LC_ALL": "C"}).stdout
    except (OSError, subprocess.TimeoutExpired): return ""
def usada():
    v = [int(x) for f in glob.glob("/sys/class/drm/card*/device/mem_info_vram_used") if (x := lee(f).strip()).isdigit()]
    if not v: v = [int(x) * 2**20 for x in orden("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits").split() if x.isdigit()]
    return max(v, default=0) / 2**30

nv = orden("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader").strip().splitlines()
vram = [int(x) for f in glob.glob("/sys/class/drm/card*/device/mem_info_vram_total") if (x := lee(f).strip()).isdigit()]
if nv: grafica = " + ".join(x.replace(",", " ·") for x in nv)
else:
    g = re.findall(r"(?:VGA|3D|Display)[^:]*: (.+)", orden("lspci"))
    g = [(re.findall(r"\[([^\]]+)\]", x) or [x])[-1] for x in g]
    # vulkaninfo, si está, da el nombre exacto («RX 5700 XT» en vez de «5600/5700»)
    vk = [re.sub(r"\s*\(.*", "", x).strip() for x in re.findall(r"deviceName\s*= (.+)", orden("vulkaninfo", "--summary")) if "llvmpipe" not in x]
    g = list(dict.fromkeys(vk)) or g
    grafica = (" + ".join(g) or "no detectada") + (f" · {max(vram) / 2**30:.0f} GB" if vram else "")
cpu = (re.findall(r"model name\s*: (.+)", lee("/proc/cpuinfo")) or [platform.processor() or "no detectado"])[0]
cpu = re.sub(r"\(R\)|\(TM\)|CPU|\s@.*", "", cpu); cpu = re.sub(r"\s+", " ", cpu).strip()
ram = re.search(r"MemTotal:\s+(\d+)", lee("/proc/meminfo"))
ram = f"{-(-int(ram[1]) // 2**21) * 2} GB" if ram else "no detectada"
so = (re.findall(r'^PRETTY_NAME="?([^"\n]+)', lee("/etc/os-release"), re.M) or [platform.system() + " " + platform.release()])[0]

# ---- la prueba
TEXTO = ("Una gráfica tiene su propia memoria, separada de la del resto del ordenador. Es pequeña, pero muy rápida. Cuando un modelo cabe entero en ella, "
         "cada palabra se calcula sin salir de la tarjeta. Cuando no cabe, una parte se queda en la memoria normal y los datos tienen que viajar por la placa, "
         "que es un camino mucho más lento. Por eso dos equipos con la misma gráfica pueden dar resultados distintos: cambian la memoria, el procesador, "
         "el programa y los ajustes. También influye lo que esté abierto al mismo tiempo, como un navegador o una videollamada. ")
azar = random.randrange(10**6)   # texto distinto cada vez: si no, el servidor reutiliza lo ya leído y la lectura sale inflada
LEER = "Resume en 3 frases estas notas:\n\n" + "\n".join(f"Nota {azar + i}. {TEXTO}" for i in range(14))
PRUEBAS = [("calentar", "Di hola en una frase.", 30), ("explicar 1", "Explica en unas 250 palabras qué es la fotosíntesis, para bachillerato.", 300),
           ("explicar 2", "Explica en unas 250 palabras cómo funciona una vacuna, para bachillerato.", 300),
           ("programar", "Escribe en Python una función que diga si un número es primo, con comentarios y 3 ejemplos de uso.", 300), ("leer", LEER, 100)]


def una(nombre, texto, n):
    b = {"model": modelo, "messages": [{"role": "user", "content": texto}], "max_tokens": n, "stream": True, "stream_options": {"include_usage": True}}
    t0, primero, trozos, uso = time.time(), None, 0, {}
    with pide(base + "/v1/chat/completions", b) as r:
        for l in r:
            l = l.decode("utf-8", "ignore").strip()
            if not l.startswith("data:") or l.endswith("[DONE]"): continue
            d = json.loads(l[5:]); uso = d.get("usage") or uso
            for c in d.get("choices") or []:
                dd = c.get("delta") or {}
                if dd.get("content") or dd.get("reasoning_content") or dd.get("reasoning"):
                    primero, trozos = primero or time.time(), trozos + 1
    fin, gen, pro = time.time(), uso.get("completion_tokens") or trozos, uso.get("prompt_tokens")
    return {"prueba": nombre, "leidos": pro, "escritos": gen, "s_primer_token": round((primero or fin) - t0, 2),
            "lee": round(pro / (primero - t0), 1) if pro and primero else None, "escribe": round((gen - 1) / (fin - primero), 1) if primero and gen > 20 and fin > primero else None}


print(f"Servidor: {base} · modelo: {modelo}\nMidiendo (1 a 5 minutos). Cierra videollamadas y juegos: comparten la gráfica.\n", flush=True)
antes, res, tope = usada(), [], 0
try:
    for p in PRUEBAS:
        res.append(una(*p)); x = res[-1]; tope = max(tope, usada())
        print(f"  {x['prueba']:11} escribe {x['escribe'] or '—'} tok/s" + (f" · lee {x['lee']} tok/s ({x['leidos']} tokens)" if p[0] == "leer" else "") + ("   (no cuenta)" if p[0] == "calentar" else ""), flush=True)
except urllib.error.HTTPError as e:
    sys.exit(f"El servidor respondió con un error {e.code}: {e.read()[:300].decode('utf-8', 'ignore')}")
except OSError as e:
    sys.exit(f"Se cortó la conexión con el servidor: {e}")
v = {x["prueba"]: x for x in res}
exp = [x for x in (v["explicar 1"]["escribe"], v["explicar 2"]["escribe"]) if x]
if not exp: sys.exit("El modelo contestó con muy poco texto y no se puede medir. Prueba con otro.")
exp = sum(exp) / len(exp); f = lambda x: f"{x:.1f}" if x else "—"
print(f"\nUna página (521 tokens) te tarda unos {521 / exp:.0f} segundos.\n\nPara compartirlo, copia esto:\n\n"
      f"| Gráfica | Procesador y RAM | Sistema | Modelo | Explicar | Programar | Leer |\n|---|---|---|---|---|---|---|\n"
      f"| {grafica} | {cpu} · {ram} | {so} | {modelo} | {f(exp)} | {f(v['programar']['escribe'])} | {f(v['leer']['lee'])} |\n")
if tope: print(f"Memoria de la gráfica durante la prueba: {tope:.1f} GB (incluye el escritorio).")
print("Añade tú el programa y su versión, y el archivo del modelo (por ejemplo Q4_K_M).\nEnvíalo aquí: https://github.com/CaosByteLab/caosbyte-ia-local/issues/new?template=resultado.yml")
if A.json: json.dump({"grafica": grafica, "cpu": cpu, "ram": ram, "sistema": so, "modelo": modelo, "pruebas": res}, open(A.json, "w"), ensure_ascii=False, indent=1)
