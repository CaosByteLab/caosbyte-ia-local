# Procedimientos

Recetas paso a paso, sacadas de lo que funcionó (y de lo que falló) en las pruebas. Los números de referencia están en `REGISTRO.md`.
Rutas relativas a esta carpeta (`~/Proyectos/pruebas-ia-local/`).

## 0. Reglas de oro (valen para todo)
1. **Copia antes de tocar:** `cp archivo archivo.bak-$(date +%Y%m%d)`.
2. **Prueba al lado, no encima:** carpeta nueva, servidor de pruebas (puerto 8082) o rama de git.
3. **Una cosa cada vez**, y mide antes y después **con el PC libre** (sin videollamadas). Repite la primera medición: la carga inicial engaña.
4. **Verifica lo descargado** (sha256) y **autoriza a propósito** cualquier programa nuevo.
5. **Vigila la GPU:** las pruebas largas, con `herramientas/vigilante-gpu.sh`.
6. **"Se ve bien" no es una prueba:** ejecútalo, compruébalo con un caso concreto, y si es un servicio, **reinicia el PC**.
7. **Mira antes de borrar** qué lo usa: `grep -rl nombre ~/.local/bin ~/.config/systemd/user ~/.continue ~/.local/share/llama-models/modelos.ini`.

---

## 1. Elegir un modelo nuevo
1. ¿Cabe? En RAM + VRAM: 32 GB + 8 GB. El archivo menos ~1 GB de margen debe caber en la RAM libre (~24 GB).
2. ¿Qué tipo es?
   - **Denso** (todo se usa en cada palabra): 8-9B van bien en la GPU. A partir de ~14B, la mitad queda en la RAM y va lento (4-8 tok/s).
   - **MoE** (p. ej. 35B-A3B): la velocidad depende de los parámetros **activos**, y el conocimiento, del **total**.
3. ¿Lo soporta llama.cpp? Busca el nombre de su arquitectura:
   `for f in ~/.local/llama.cpp/actual/*.so; do strings $f | grep -ioE '\bNOMBRE[a-z0-9_]*\b'; done | sort -u`
4. ¿Hay versión sin censura? Prefiere **Heretic** a abliterated (fue la que mejor funcionó). Lee las notas del autor: Qwen4 V1, por ejemplo, seguía censurando en español.
5. Desconfía de las cifras del fabricante (Spark-X prometía mucho y falló en tus pruebas). Las que más importan: herramientas (BFCL), seguir instrucciones (IFBench) y no inventar (RelyToolBench).

## 2. Descargar
```fish
python3 -I herramientas/descargar.py REPO ARCHIVO CARPETA
ln -sfn "/mnt/nuevovol/IA Local/modelos-llm/CARPETA" ~/.local/share/llama-models/CARPETA
```
- Siempre a **"Nuevo vol"**: el disco del sistema tiene poco espacio y snapper retiene lo borrado.
- Enlace **sin espacios**. Si el modelo viene en varias partes, enlaza **la carpeta**, no el archivo.
- Elige la cuantización: **Q5_K_M** para modelos de 4-9B; **IQ3_XXS/IQ4_XS** para MoE grandes. Por debajo de ~3 bits la calidad cae mucho.

## 3. Examinarlo (servidor de pruebas)
Sigue `examenes/` y su sección en `LEEME.md`: servidor en el 8082 con `examenes/servidor-pruebas.ini`, y luego
`herramientas/vigilante-gpu.sh python3 -I examenes/examen.py candidato qwen3.5-9b nemotron-e4b --vision ...`

Qué exigir para sustituir a un modelo actual: **herramientas 5/5**, razonamiento 8/8, la serpiente que funcione, **que no finja acciones**, que no invente datos y que el español sea bueno.

## 4. Ajustar un MoE grande a 8 GB de VRAM (receta de Qwen4)
1. Empieza con todos los expertos en la RAM: `n-cpu-moe = <nº de capas>` (40 en Qwen4). Mide la velocidad y la VRAM.
2. Baja `n-cpu-moe` de 2 en 2 (más expertos en la GPU) hasta ~6.5-7 GB de VRAM. **No pases de ~7.4 GB con la ventana llena.**
3. Añade `batch-size = 2048` y `ubatch-size = 2048`: la lectura pasó de 46 a 82-94 tok/s.
4. **Contexto:** súbelo y haz la **prueba de la ventana llena** (`examenes/documento-largo.py`). Si la VRAM pasa de ~7.5 GB, sube `n-cpu-moe` en 1.
   - Síntoma de desborde: de pronto va 5 veces más lento (el modo pensante cayó a 2.2 tok/s a 32k).
5. Comprueba que no hay reinicios: `journalctl -k | grep 'ring .* timeout'`.

## 5. MTP (decodificación especulativa)
1. Necesitas el módulo MTP del modelo (archivo `mtp-*.gguf`). Mira si el GGUF ya lo trae: busca `mtp` o `nextn` en sus primeros MB.
2. En `modelos.ini`: `spec-type = draft-mtp`, `model-draft = …mtp….gguf` y `spec-draft-n-max = 1`.
3. Prueba `n-max` = 1, 2 y 3 con `examenes/velocidad.py` (mira "MTP aceptados"). **En este PC ganó 1** (82-93 % de aciertos); 3 fue más lento que no usar MTP.
4. El módulo ocupa VRAM: quizá tengas que subir `n-cpu-moe` en 1.

## 6. Calibrar un parche LoRA (p. ej. Heretic V2)
1. En el servidor de pruebas, carga el modelo con `lora = ruta.gguf`: la escala se cambia en cada petición sin recargar.
2. `python3 -I examenes/escala-lora.py NOMBRE http://127.0.0.1:8082 0,1,1.25,1.5`
3. Elige la **escala más baja** con 8/8 respuestas, 8/8 razonamiento y **sin caracteres chinos colados**. Para Qwen4 fue 1.25.
4. En `modelos.ini`: `lora-scaled = ruta.gguf:1.25`.

## 7. Actualizar llama.cpp
1. `herramientas/comparar-llamacpp.sh bXXXXX`: descarga y mide la nueva contra la actual.
2. Si es igual o mejor: `ln -sfn bXXXXX ~/.local/llama.cpp/actual && systemctl --user restart llama-server`
3. Prueba todos los modelos (un saludo y una llamada a herramienta). Si algo falla, vuelve con `ln -sfn <anterior> …`.

## 8. Integrar un modelo nuevo en todo
1. **`modelos.ini`** (copia antes): nueva sección `[nombre]`. Después `systemctl --user restart llama-server`.
2. **Open WebUI:** desde la interfaz (Espacio de trabajo → Modelos) o copiando una entrada en la base de datos `webui.db` (copia antes y para Open WebUI). Pon descripción, herramientas, visión e instrucciones, y actualiza `ui.model_order_list` y `ui.default_models` si cambias el modelo por defecto.
3. **`qwen`:** añade el atajo en el diccionario `MODELOS` de `configuracion/qwen.py`.
4. **Continue:** nueva entrada en `configuracion/continue-config.yaml` (`tool_use` e `image_input` si los soporta).
5. **`qwen_local`:** diccionario `MODELOS` de `configuracion/qwen-mcp.py`, y el texto de `CLAUDE-global.md`.
6. **Page Assist** guarda su configuración en el navegador: elige el modelo a mano.
7. Si sustituye a otro: busca referencias al viejo (regla 7) **antes** de borrarlo.

## 9. Reglas e instrucciones para modelos pequeños
- **Funcionan:** disparadores concretos ("si te preguntan población, censo, precio…") con **la frase exacta** que deben decir, y límites medibles ("máximo 5 pasos, termina el ejercicio").
- **No funcionan:** reglas que piden juicio ("si no estás seguro", "si la tarea es larga").
- Ponlas **al principio** de las instrucciones y **pruébalas** comparando antes y después con el mismo caso.
- Lo que deba cumplirse siempre va **en el código**, no en las instrucciones (como el detector de bucles de Terminal).

## 10. Servicios nuevos (systemd de usuario)
1. Archivo en `~/.config/systemd/user/`, y luego `systemctl --user daemon-reload` y `enable --now`.
2. **Cuidado con los ciclos:** llama-server tiene `After=default.target`. Un servicio con `WantedBy=default.target` **no puede** llevar `After=llama-server.service`: systemd lo descarta al arrancar (pasó con ia-coordinador).
3. Comprueba con `systemd-analyze --user verify archivo.service` y, sobre todo, **reiniciando el PC**.
4. Los servicios no saben dónde está la pantalla si arrancan antes que el escritorio: consulta `systemctl --user show-environment` cuando lo necesites (arreglo del sudo de Open WebUI).

## 11. RustingStrata (motor alternativo para MoE)
- Programa: `~/.local/rustingstrata/vX/rustingstrata`. Versiones en GitHub RustingStudio/RustingStrata; verifica la huella `digest` de la versión. **No uses** su instalador `curl | sh`.
- Arranque seguro en RDNA1: `STRATA_VK_ATTN_BUDGET=16777216` (la mitad del valor por defecto), `--gpu --backend vulkan --kv q8 --think false`.
- Calibración, con vigilante: `herramientas/vigilante-gpu.sh …/rustingstrata calibrate --model M.gguf --mtp-model MTP.gguf --backend vulkan --ctx 32768 --kv q8 --prefill-cpu --threads 6 --minutes 20`
- En este PC: **escribe ~50 % más rápido** que llama.cpp, pero **lee ~3 veces más lento** (no hay matrices cooperativas). Por eso solo se usa para charlar (`qwen4-rapido`).
- Con otra GPU (RDNA3+/NVIDIA) habría que recalibrar; probablemente se volvería la mejor opción.
- **Desde el 2026-12-19 ya no se usa:** PolyStrata ocupa su puesto (sección 11b). El servicio sigue instalado y el coordinador vuelve a usarlo con `SERVICIO = "rustingstrata"`.

## 11b. PolyStrata (motor de `qwen4-rapido` desde 2026-12-19)
- **Qué es:** fork de Strata con caché de expertos, por **ROCm**. El paquete `strata-poly-linux-x64-hip-rdna1-*.tar.gz` de GitHub (simplexai-labs/PolyStrata) **trae su propio ROCm** en `rocm/lib`, así que no se instala nada en el sistema. Verifica el sha256 contra el `digest` de la release.
- **Dónde:** `~/.local/polystrata`, que enlaza a `/mnt/nuevovol/IA Local/motores/polystrata-vX/`:
  - `app/`: binario, ROCm y perfiles de expertos;
  - `repo/`: `git clone --depth 1 --branch vX`, la misma versión que el binario;
  - `repo/terminal/.venv`: `pip install --only-binary=:all: -r requirements.txt`;
  - `packs/<modelo>/tokenizer`: `.venv/bin/python tools/strata_tokenizer.py --gguf M.gguf --out packs/<modelo>`;
  - `strata-qwen4-rapido.json`: la configuración del servidor.
- **Ajustes que importan:**
  - `--max-vram-mib 6200 --vram-reserve-mib 768`: con 5600 escribía a 8.65 tok/s, y con 6400 la VRAM llegaba a 7.46 GB, justo en el tope;
  - `--threads 6 --kv q8_0 --kv-whole --max-context 32768`;
  - en el JSON, `"reasoning_effort": "none"` (sin eso, piensa y devuelve respuestas vacías) e `"idle_unload_s": 900`.
- **Servicio:** `polystrata` (static, lo enciende el coordinador). Lanza `serve/server.py --engine strata --config … --port 8083`.
- **Límites:**
  - **sin LoRA**: responde 7 de 8 peticiones del examen de censura, frente a 8 de 8 con el parche;
  - sin visión;
  - herramientas sin probar;
  - las 1-2 primeras peticiones tras arrancar tardan 15-35 s, mientras llena la caché.
- **No usar:** `HSA_OVERRIDE_GFX_VERSION=10.3.0` ni el ROCm de `/opt/rocm` (da segfault con gfx1010).
- **Medir:** `resultados/2026-12-19-motores-moe/medir-poly.sh` y `bench.py`.

## 12. Si algo deja de responder
```fish
systemctl --user status ia-coordinador llama-server open-webui   # ¿están activos?
ss -ltn | grep -E ':80(80|81|83|85)'                            # ¿quién escucha?
journalctl --user -u ia-coordinador -n 30                        # registros
journalctl -k --since today | grep 'ring .* timeout'             # ¿reinicios de GPU?
```
- **Puerto 8081 vacío:** el coordinador no arrancó → `systemctl --user start ia-coordinador` y revisa su registro.
- **Volver al montaje sin coordinador:** `systemctl --user disable --now ia-coordinador`, pon `--port 8081` en `servicios/llama-server.service`, y luego `daemon-reload` y reinicia llama-server.
