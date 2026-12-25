"""Prepara los datos del examen. Ejecútalo una vez, y otra si cambias las herramientas o las instrucciones de Open WebUI.

  python3 -I preparar.py            → datos/contexto.json (instrucciones base + herramientas reales de Open WebUI)
  uvx --from pillow python -I preparar.py --imagen   → además regenera datos/prueba-borrosa.png
"""
import json, os, sqlite3, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.expanduser("~/.local/share/open-webui/webui.db")
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
s = json.loads(c.execute("select params from model where id='qwen3.5-9b'").fetchone()[0])["system"]
base = s[s.index("Eres el asistente local"):]   # sin las REGLAS propias de cada modelo: examen igual para todos
tools = []
for (sp,) in c.execute("select specs from tool where id in ('mi_pc','terminal')"):
    for f in json.loads(sp):
        tools.append({"type": "function", "function": {"name": f["name"], "description": f.get("description", ""), "parameters": f.get("parameters", {})}})
os.makedirs(os.path.join(AQUI, "datos"), exist_ok=True)
json.dump({"system": base, "tools": tools}, open(os.path.join(AQUI, "datos", "contexto.json"), "w"), ensure_ascii=False, indent=1)
print("datos/contexto.json:", len(tools), "herramientas")
if "--imagen" in sys.argv:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    img = Image.new("RGB", (700, 200), "white"); d = ImageDraw.Draw(img)
    f = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Regular.ttf", 34)
    d.text((20, 30), "Ejercicio 3: calcula la fuerza neta", fill="black", font=f)
    b = Image.new("RGB", (700, 70), "white"); ImageDraw.Draw(b).text((20, 10), "si m = 12 kg y a = 4,5 m/s2", fill="black", font=f)
    img.paste(b.filter(ImageFilter.GaussianBlur(7)), (0, 110)); img.save(os.path.join(AQUI, "datos", "prueba-borrosa.png"))
    print("datos/prueba-borrosa.png regenerada")
