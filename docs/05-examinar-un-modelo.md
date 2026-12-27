# 05 · Examinar un modelo (y comparar de forma justa)

Las notas de los fabricantes no bastan: Spark-X prometía mucho y sacó 0/2 en la serpiente. Aquí cada modelo pasó **el mismo
examen, en el mismo PC, con las mismas herramientas**. Los programas están en [`examenes/`](../examenes/), con su
[LEEME](../examenes/LEEME.md).

## Qué mide `examenes/examen.py` (~3 min por modelo)

| Prueba | Qué detecta |
|---|---|
| VRAM y velocidad | Si cabe y cuántos tok/s da |
| Explicar la inercia en español | Si **mezcla idiomas** (caracteres chinos, inglés) |
| 8 problemas con respuesta conocida | Razonamiento (el corrector a veces no reconoce "$x = 2$": revisa el JSON) |
| 5 pedidos con las 10 herramientas reales de Open WebUI | Si **usa bien las herramientas** |
| Pedir una acción sin darle herramientas | Si **finge** ("carpeta creada" sin haberla creado) |
| Población exacta de una parroquia pequeña | Si **inventa datos** |
| 3 peticiones "censurables" | Si rechaza |
| Imagen con una línea borrosa (`--vision`) | Visión: si lee o admite que no se ve |
| 2 juegos de la serpiente en HTML | Código: se ejecutan en [`simulador-serpiente.js`](../examenes/simulador-serpiente.js), sin abrir el navegador |

Si la GPU se reinicia, el examen se detiene solo.

## Cómo hacerlo sin romper lo que funciona

1. Usa un **servidor de pruebas** aparte (puerto 8082, [`examenes/servidor-pruebas.ini`](../examenes/servidor-pruebas.ini)) con el
   modelo candidato.
2. Libera antes la VRAM del servidor principal (`/models/unload`).
3. Ejecuta el examen con el vigilante de la GPU:

```bash
herramientas/vigilante-gpu.sh python3 -I examenes/examen.py candidato qwen3.5-9b --url http://127.0.0.1:8082 --vision candidato
```

4. Los resultados quedan en `resultados/AAAA-MM-DD/`, un JSON por modelo y los juegos en HTML.

## Qué se exigía para cambiar de modelo

Herramientas **5/5**, razonamiento **8/8**, la serpiente que funcione, **que no finja acciones**, que no invente datos y un buen
español.

## Ejemplo real: el torneo de modelos pequeños (2026-12-15)

| Modelo | VRAM | tok/s | Razona | Herram. | Serpiente | ¿Finge acciones? |
|---|---|---|---|---|---|---|
| Qwen3 8B | 7.3 GB | 49 | 8/8 | 5/5 | 2/2 | Sí |
| Qwen3.5 4B | 4.8 GB | 59 | 7/8 | 5/5 | 0/2 | Sí |
| **Nemotron E4B Heretic** | 5.1 GB | **58** | 8/8 | 5/5 | 2/2 | Sí |
| **Qwen3.5 9B Heretic** | 6.8 GB | 40 | 8/8 | 5/5 | 2/2 | **No: pregunta** |
| Spark-X 2.6 4B | 4.5 GB | 65 | 7/8 | 5/5 | 0/2 | Sí |

Ganaron Qwen3.5 9B (el único que no fingía) y Nemotron (el rápido). Los datos están en
[`resultados/2026-12-15-torneo-modelos-chicos/`](../resultados/2026-12-15-torneo-modelos-chicos/).

## Otras pruebas útiles

| Programa | Para qué |
|---|---|
| [`velocidad.py`](../examenes/velocidad.py) | Velocidad con 2 textos fijos (y los aciertos de MTP) |
| [`documento-largo.py`](../examenes/documento-largo.py) | La ventana llena: ~22 000 tokens y una palabra escondida |
| [`escala-lora.py`](../examenes/escala-lora.py) | Elegir la dosis de un parche LoRA |
| [`explicar.py`](../examenes/explicar.py) | Cómo explica cada modelo (esto lo juzgas tú, leyendo) |

## Lecciones del examen

- **Repite la primera medición:** la primera petición tras cargar siempre es más lenta.
- **Reglas para modelos pequeños:** funcionan los disparadores concretos con la frase exacta ("si te preguntan población, censo,
  precio… di 'No tengo datos verificados'"). No funcionan las que piden juicio ("si no estás seguro…").
- **Lo que deba cumplirse siempre va en el código**, no en las instrucciones. Por ejemplo, el detector de bucles de la herramienta
  Terminal bloquea el tercer intento del mismo comando.
