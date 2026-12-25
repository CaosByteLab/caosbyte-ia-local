"""Convierte la lista de ids que imprime strata-poly en texto, con el tokenizer.json (BPE de bytes, estilo GPT-2).
Uso: python -I detok.py tokenizer.json salida.out"""
import json, re, sys

tok = json.load(open(sys.argv[1], encoding="utf-8"))
inv = {i: t for t, i in tok["model"]["vocab"].items()}
for a in tok.get("added_tokens", []):
    inv[a["id"]] = a["content"]

# Tabla inversa del "byte-level" de GPT-2: cada byte 0-255 se escribe como un carácter imprimible.
bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
cs = bs[:]; n = 0
for b in range(256):
    if b not in bs:
        bs.append(b); cs.append(256 + n); n += 1
byte_de = {chr(c): b for b, c in zip(bs, cs)}

texto = open(sys.argv[2]).read()
lineas_ids = [l for l in texto.splitlines() if re.fullmatch(r"\s*\d+(,\d+)*\s*", l)]   # solo ids y comas
ids = [int(x) for x in lineas_ids[-1].split(",")] if lineas_ids else []
crudo = "".join(inv.get(i, f"<{i}>") for i in ids)
print(bytes(byte_de.get(ch, 63) for ch in crudo).decode("utf-8", errors="replace"))
