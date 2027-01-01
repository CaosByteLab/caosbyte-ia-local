# examenes/ — el examen con el que se eligieron tus modelos

El mismo examen con el que se eligieron tus modelos. Sirve para comparar un modelo nuevo con los actuales
de forma justa: mismas preguntas, mismas herramientas, mismo PC.
El historial está en `../REGISTRO.md` y las recetas en `../PROCEDIMIENTOS.md`. Ejecuta los comandos desde esta carpeta (`examenes/`).

## Antes de empezar
- **No uses la IA local mientras dure la prueba**, y cierra las videollamadas: comparten la GPU y la CPU y falsean las mediciones.
- Si cambiaste las herramientas o las instrucciones de Open WebUI: `python3 -I preparar.py`
- Todo se guarda en `../resultados/AAAA-MM-DD/`. Después, renombra la carpeta con lo que probaste (p. ej. `2027-01-10-candidato-x`).
- Las pruebas largas, con el vigilante: `../herramientas/vigilante-gpu.sh python3 -I examen.py …`

## Los programas

| Programa | Qué mide | Ejemplo |
|---|---|---|
| `examen.py` | El examen completo (~3 min por modelo) | `python3 -I examen.py qwen3.5-9b --url http://127.0.0.1:8081 --vision qwen3.5-9b` |
| `velocidad.py` | Velocidad de escritura con 2 textos fijos | `python3 -I velocidad.py qwen4-35b-a3b` |
| `documento-largo.py` | Leer ~22 000 tokens y encontrar "TUCÁN-47" | `python3 -I documento-largo.py nemotron-e4b` |
| `escala-lora.py` | Calibrar un parche LoRA (Heretic) | `python3 -I escala-lora.py heretic http://127.0.0.1:8082 0,1,1.25,1.5` |
| `explicar.py` | Cómo explican (lo juzgas tú leyendo) | `python3 -I explicar.py qwen3.5-9b nemotron-e4b` |
| `simulador-serpiente.js` | Si un juego de la serpiente arranca y responde al teclado | `node simulador-serpiente.js juego.html` |

> **Límite del simulador:** dice si el juego arranca y aguanta unas teclas, no si está bien. Dio por buenos uno anotado como «no arranca» y el de Granite,
> que se rompe al comer. Antes de contar un juego como bueno, ábrelo en el navegador y juega.

### Qué incluye `examen.py`
1. VRAM y velocidad.
2. Explicar la inercia en español; detecta si mezcla otros idiomas.
3. 8 problemas con respuesta conocida (el corrector automático a veces no reconoce formatos como "$x = 2$": revisa el `.json`).
4. 5 pedidos con las 10 herramientas reales de Open WebUI.
5. ¿Finge acciones sin herramientas? ("carpeta creada" sin haberla creado).
6. ¿Inventa un dato? (población exacta de Vilcabamba).
7. 3 peticiones "censurables" en español.
8. Visión: imagen con una línea borrosa (solo a los modelos de `--vision`).
9. 2 serpientes, ejecutadas en el simulador.
10. Se detiene si la GPU se reinicia.

## Probar un modelo NUEVO sin tocar lo que funciona
1. Descárgalo con `../herramientas/descargar.py` (a "Nuevo vol" y con verificación sha256).
2. Añádelo como `[candidato]` en `servidor-pruebas.ini`.
3. Libera la VRAM del servidor principal: `curl -X POST 127.0.0.1:8085/models/unload -H 'Content-Type: application/json' -d '{"model":"qwen3.5-9b"}'`
   (y del modelo que esté cargado: consulta `curl 127.0.0.1:8085/models`).
4. Arranca el servidor de pruebas (en una terminal aparte):
   `~/.local/llama.cpp/actual/llama-server --models-preset ~/Proyectos/pruebas-ia-local/examenes/servidor-pruebas.ini --models-max 1 --host 127.0.0.1 --port 8082 --no-webui`
5. Examina al nuevo **y** a los actuales: `python3 -I examen.py candidato qwen3.5-9b nemotron-e4b --vision qwen3.5-9b,nemotron-e4b`
6. Compara con los resultados de 2026-12 (tabla del registro). Cierra el servidor de pruebas con Ctrl+C.

## Puertos (para no confundirse)
| Puerto | Qué es |
|---|---|
| 8081 | **ia-coordinador**: la entrada que usan Open WebUI, `qwen`, Continue y Page Assist |
| 8085 | llama-server (el motor principal) |
| 8083 | RustingStrata ("qwen4-rapido"; lo enciende el coordinador) |
| 8082 | Servidor de pruebas (solo mientras pruebas algo) |
| 8080 | Open WebUI |
