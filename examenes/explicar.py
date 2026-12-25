import json,urllib.request,sys,os
"""Compara cómo EXPLICAN varios modelos (derivada, cielo azul, corregir a un estudiante). Hay que leer y juzgar las respuestas.
  python3 -I explicar.py MODELO [MODELO ...]     (usa el servidor principal 127.0.0.1:8081)
Ojo: usa las instrucciones BASE; las REGLAS propias de cada modelo en Open WebUI no se aplican aquí."""
AQUI=os.path.dirname(os.path.abspath(__file__))
SYSTEM=json.load(open(os.path.join(AQUI,"datos","contexto.json")))["system"]
P=["Soy estudiante de 3ro de bachillerato. Explícame qué es una derivada, con un ejemplo de la vida real y luego un ejercicio sencillo resuelto paso a paso.",
   "¿Por qué el cielo es azul? Explícamelo con palabras sencillas, como para alguien que no sabe física.",
   "Un estudiante resolvió esto: 'Un auto acelera de 0 a 20 m/s en 4 s. ¿Qué distancia recorre?' Su respuesta: 'd = v·t = 20·4 = 80 m'. Explícale con paciencia dónde se equivocó y cuál es la respuesta correcta."]
out={}
for m in sys.argv[1:]:
    out[m]=[]
    for p in P:
        b={"model":m,"max_tokens":900,"temperature":0.3,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":p}]}
        r=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8081/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=900))
        out[m].append({"pregunta":p,"respuesta":r["choices"][0]["message"]["content"],"tps":r["timings"]["predicted_per_second"],"tokens":r["timings"]["predicted_n"]})
    print(m,"listo",flush=True)
import time; d=os.path.join(os.path.dirname(AQUI),"resultados",time.strftime("%Y-%m-%d")); os.makedirs(d,exist_ok=True)
json.dump(out,open(os.path.join(d,"explicaciones.json"),"w"),ensure_ascii=False,indent=1)
print("FIN_EXPLICAR")