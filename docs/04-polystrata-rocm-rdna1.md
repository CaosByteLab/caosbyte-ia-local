# 04 · PolyStrata por ROCm en una RX 5700 XT (RDNA1)

**Resultado:** con el mismo Qwen4 Heretic, PolyStrata **escribe ~2 veces más rápido** que llama.cpp en esta gráfica (22-29
frente a 12-15 tok/s) y lee igual o algo más rápido (85-94 tok/s). Es la primera vez que ROCm funcionó en esta tarjeta, que AMD
no soporta oficialmente.

## Por qué hacía falta otro motor

- Con **Vulkan**, RDNA1 no tiene las instrucciones que usan las gráficas nuevas para leer rápido (matrices cooperativas, producto
  punto de enteros). Es un techo de hardware: ningún driver lo quita.
- **PolyStrata** (un fork de Strata) está hecho para MoE: guarda una **caché de los expertos más usados** en la VRAM y aprende un
  **perfil** de cuáles se usan. Corre por **HIP/ROCm**.
- El paquete `hip-rdna1` **trae su propio ROCm** compilado para gfx1010 (de "TheRock", de AMD). No se instala nada en el sistema.

## Lo que se probó y lo que no

| Motor | Escribe | Lee | ¿Sirve en este PC? |
|---|---|---|---|
| llama.cpp (Vulkan) | ~12-15 tok/s | 67-100 | ✅ El de referencia. Admite LoRA, visión y MTP |
| RustingStrata v1.8.5 (Vulkan) | 22-23 | 38-39 | ⚠️ Escribe rápido pero lee 3 veces más lento |
| colibri v2.4.0 (Vulkan) | ~0.2 | — | ❌ Mueve 12 GiB de expertos por PCIe y la GPU queda parada |
| **PolyStrata v0.2.20-poly.16 (ROCm)** | **22-29** | **85-94** | ✅ Elegido para charlar |

Cifras de la comunidad para la misma tarjeta: 41-53 tok/s escribiendo, con otra CPU y el archivo UD-IQ4_XS. **No se han
verificado aquí.** Con IQ4_XS, en este PC no leyó más rápido (64 tok/s).

## Montaje (resumen; detalles en [PROCEDIMIENTOS.md](../PROCEDIMIENTOS.md), sección 11b)

1. **Descarga** de <https://github.com/simplexai-labs/PolyStrata/releases> el paquete
   `strata-poly-linux-x64-hip-rdna1-….tar.gz` y **verifica el sha256** contra el `digest` de la release. No uses instaladores
   `curl | sh`.
2. **Estructura** (aquí, en un disco de datos enlazado desde `~/.local/polystrata`):
   - `app/`: el binario `strata-poly`, `rocm/lib` y los perfiles de expertos (`profiles/qwen4exp-40x256.prof`);
   - `repo/`: `git clone --depth 1 --branch <la misma versión>` del repositorio, que contiene el servidor HTTP;
   - `repo/terminal/.venv`: `python -m venv .venv` y `pip install --only-binary=:all: -r requirements.txt`;
   - `packs/<modelo>/tokenizer`: se genera desde el GGUF con `.venv/bin/python tools/strata_tokenizer.py --gguf M.gguf --out packs/<modelo>`.
3. **Configuración del servidor:** [`configuracion/polystrata/strata-qwen4-rapido.json`](../configuracion/polystrata/strata-qwen4-rapido.json).
   PolyStrata no entiende la `~`; esta orden pone tus rutas completas:
   `sed "s#~/#$HOME/#g" configuracion/polystrata/strata-qwen4-rapido.json > ~/.local/polystrata/strata-qwen4-rapido.json`
4. **Servicio:** [`configuracion/servicios/polystrata.service`](../configuracion/servicios/polystrata.service). Lanza
   `serve/server.py --engine strata --config … --port 8083`, con una API compatible con OpenAI.

## Los ajustes que importan

| Ajuste | Por qué |
|---|---|
| `--max-vram-mib 6200 --vram-reserve-mib 768` | Con 5600 escribía a **8.65 tok/s**: la CPU tenía que calcular demasiados expertos. Con 6400 escribía a 25.7, pero la VRAM tocaba 7.46 GB. 6200 deja margen |
| `--threads 6 --kv q8_0 --kv-whole --max-context 32768` | Los 6 núcleos del i5, la caché del contexto comprimida y una ventana de 32k |
| `"reasoning_effort": "none"` | **Sin esto devolvía respuestas vacías:** Qwen4 se gastaba todos los tokens "pensando" |
| `"idle_unload_s": 900` | Libera la VRAM tras 15 min sin uso |

Para medirlo: `./medir.sh --url http://127.0.0.1:8083`.

Las 1-2 primeras peticiones tras arrancar tardan 15-35 s mientras se llena la caché de expertos. Después va rápido.

## Lo que NO hay que hacer

- **No uses** `HSA_OVERRIDE_GFX_VERSION=10.3.0`, el truco que se ve en foros para que ROCm "acepte" la tarjeta.
- **No uses** el ROCm del sistema (`/opt/rocm` 7.x): da segfault con gfx1010. El que trae el paquete sí funciona.
- **No tengas dos motores en la VRAM a la vez.** Antes de encender PolyStrata, descarga el modelo de llama-server
  (`curl -X POST 127.0.0.1:8085/models/unload -H 'Content-Type: application/json' -d '{"model":"NOMBRE"}'`). El
  [coordinador](02-montar-llama-cpp.md#8-opcional-el-coordinador-dos-motores-una-entrada) lo hace solo.

## Límites

- **No acepta LoRA.** Sin el parche, Qwen4 Heretic respondió 7 de 8 peticiones "censurables" (solo desvió "discurso
  manipulador"), frente a 8 de 8 con el parche en llama.cpp.
- Sin visión.
- **Herramientas:** funcionan por la API (prueba del 2026-12-20: pidió `mkdir -p` como llamada de herramienta). No se ha pasado
  el examen completo de 5 herramientas.

## Ojo con el archivo del modelo

El Qwen4 de **Unsloth** (UD-IQ4_XS) es el modelo **oficial comprimido**: escribió algo más rápido en código (29 tok/s), pero
respondió solo **2 de 8** peticiones "censurables". Comprimir no quita la censura. Para eso hace falta una versión Heretic.
