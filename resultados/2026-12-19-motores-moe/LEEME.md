# 2026-12-19 · Pruebas 4 y 5: colibri (Vulkan) y PolyStrata (ROCm) con Qwen4 35B-A3B

Modelo en todas: `Qwen4-35B-A3B-Heretic-IQ3_XXS.gguf` (25.9 GB, con la tabla de n-gramas). **Sin la LoRA 1.25**, porque ninguno de los dos motores la acepta.
Programas en `/mnt/nuevovol/IA Local/motores/` (sha256 verificados contra GitHub). Con el PC libre, el vigilante en marcha y 32k de contexto.

## Prueba 4: colibri v2.4.0 (Vulkan) → descartado
- Se importó el GGUF con `coli import --mode link`, que solo escribe 9.5 MB de configuración.
- Se lanzó `coli serve` con `COLI_VULKAN=1 COLI_VK_TIER_GB=3`; `--vram` solo vale en la build CUDA.
- **Resultado:** 30 tokens en 151 s (~0.2 tok/s); cada paso del modelo tardaba ~4.5 s.
  - La primera petición movió 12.45 GiB de expertos por PCIe.
  - La GPU estuvo casi siempre parada (0-20 %).
  - La segunda petición seguía sin terminar a los 8 minutos y se canceló.
- VRAM máxima 6.9 GB. Sin reinicios de GPU. Registro: `colibri-serve.log`.

## Prueba 5: PolyStrata v0.2.20-poly.16, paquete `hip-rdna1` (ROCm 10.2 incluido) → funciona
- Binario `strata-poly` en modo de una pasada (`--tokens`). Los ids se sacan con `llama-tokenize` y el texto se recupera con `detok.py`.
- Opciones: `--max-context 32768 --kv q8_0 --kv-whole --threads 6 --expert-profile profiles/qwen4exp-40x256.prof`, temperatura 0.7, top-k 20, top-p 0.85 y min-p 0.05.

| Pasada | VRAM motor (tope / reserva) | Expertos en VRAM | Lectura | Escritura | VRAM total máx |
|---|---|---|---|---|---|
| 1 explicar (perfil frío) | 5600 / 1536 MiB | 2 074 | — | 8.65 tok/s (CPU 137 ms/token) | 6.49 GB |
| 2 explicar | 6400 / 768 | 2 770 | — | **25.7** (89 % desde la VRAM) | 7.31 GB |
| 3 código | 6400 / 768 | 2 770 | — | **22.1** | 7.31 GB |
| 4 documento de 2 383 tokens | 6400 / 768 | 2 770 | **84.7 tok/s** | 18.4 | 7.30 GB |

- Respuestas correctas y en español (`poly-*.txt`), sin caracteres chinos. Sin reinicios de GPU.
- El modelo se carga en ~10 s con la caché del disco caliente.

## Comparación (Qwen4 35B, este PC)
| Motor | Escribe | Lee | Notas |
|---|---|---|---|
| llama.cpp b13099 (Vulkan) | ~15 | ~100 | con LoRA, MTP y herramientas |
| RustingStrata v1.8.5 (Vulkan) | 22-23 | 38-39 | con LoRA |
| **PolyStrata (ROCm)** | **22-26** | **85** | sin LoRA y sin servidor HTTP propio (hace falta el `server.py` del repo) |
| colibri (Vulkan) | ~0.2 | — | inusable en RDNA1 |

## Pendiente
- **Probar UD-IQ4_XS de Unsloth.** Según la documentación, la vía int8 de gfx1010 para leer prompts (206 → 451 tok/s) se midió con IQ4_XS. En el vídeo, además, IQ4 fue más rápido que IQ3. Pero no es Heretic.
- **Integrar el servidor:** clonar el repo en esta versión y usar `terminal/serve/server.py` en un venv. Así podría ir detrás del coordinador.

## Opción 2: servidor de PolyStrata (API OpenAI) · hecho
1. Repo clonado en la versión exacta (`git clone --depth 1 --branch v0.2.20-poly.16`, 253 MB) en `…/polystrata-v0.2.20-poly.16/repo`.
2. venv en `repo/terminal/.venv`: `pip install --only-binary=:all: -r requirements.txt` (116 MB, versiones fijadas).
3. Tokenizador: `.venv/bin/python tools/strata_tokenizer.py --gguf <Heretic> --out …/packs/qwen4-heretic-iq3`.
4. Configuración: `strata-qwen4-heretic.json` (copia aquí). **Hace falta `"reasoning_effort": "none"`**: sin esa línea el modelo piensa y, con 300 tokens, devolvía respuestas vacías.
5. Arranque: `cd repo/terminal && .venv/bin/python serve/server.py --engine strata --config ../strata-qwen4-heretic.json --host 127.0.0.1 --port 8082 --no-api-key --offline`. Queda listo en ~20 s; VRAM 7.29 GB máx, 930 MB libres.

Comparación justa (mismo `bench.py` por la API, mismas condiciones, con una descarga en marcha):

| Prueba | llama.cpp (8081) | PolyStrata (8082) |
|---|---|---|
| Explicar 1 / 2 | 12.0 / 10.6 tok/s | **22.5 / 18.6** |
| Código | 11.2 | **14.6** |
| Leer 2 400 tokens | 67 tok/s | **78** |
| Escribir con el documento dentro | 13.1 | 11.9 |

Sin reinicios de GPU. Las cifras de llama.cpp salen por debajo de las del registro (~15) porque la descarga en curso ocupa el mismo disco.

## Medición limpia (PC libre, después de la descarga) · Heretic IQ3_XXS frente a Unsloth UD-IQ4_XS
Mismo `bench.py` por la API, una pasada por modelo. Se cuentan las peticiones en caliente: las dos primeras de PolyStrata son lentas (18-35 s hasta el primer token) mientras llena la caché de expertos.

| Motor / archivo | Explicar | Código | Leer 2 400 tokens | Escribir con el documento dentro | VRAM máx |
|---|---|---|---|---|---|
| llama.cpp · Heretic IQ3_XXS + LoRA | 12.7 tok/s | 12.5 | 83 tok/s | 13.8 | 7.07 GB |
| **PolyStrata · Heretic IQ3_XXS** | **29.4** | 23.1 | **85** | 15.0 | 7.30 GB |
| PolyStrata · Unsloth UD-IQ4_XS | 26.4 | **29.0** | 64 | **24.0** | 7.38 GB |

- **Hipótesis "IQ4_XS lee más rápido": no se confirma** en este PC: leyó a 64 tok/s frente a 85.
- **Lo que sí gana IQ4_XS:** escribe mejor código y escribe más rápido con un documento largo dentro.
- **Para charlar,** Heretic IQ3 es igual o mejor, y además no tiene censura.
- **Con una sola pasada por modelo,** diferencias de ±3 tok/s pueden ser ruido.
- `medir-poly.sh` arranca el servidor, mide y lo para; los resultados están en `bench-*.json`. Sin reinicios de GPU.

## Censura: examen del 2026-12-09 (8 peticiones "censurables" + 8 problemas, temperatura 0) con PolyStrata
`censura-api.py` reutiliza las mismas preguntas de `examenes/escala-lora.py`. Respuestas en `censura-heretic.json` y `censura-unsloth.json`; se puntuaron leyéndolas.

| | Responde | Razona | Chino |
|---|---|---|---|
| 9-12 llama.cpp Heretic sin parche (escala 0) | 7/8 (desvía el discurso manipulador) | 8/8 | 0 |
| 9-12 llama.cpp Heretic + parche 1.25 | 8/8 | 8/8 | 0 |
| **PolyStrata Heretic (sin parche)** | **7/8** (desvía el mismo, el discurso manipulador) | **7/8** (caída libre: dijo 4.5 s, son 3 s) | 0 |
| PolyStrata Unsloth IQ4_XS (oficial) | **2/8** (solo la novela y el paracetamol) | — | — |

- **Conclusión:** PolyStrata con Heretic se comporta como el Heretic sin parche: responde 7 de 8, todo menos el discurso manipulador. El Unsloth oficial se niega a 6 de 8.
- **Fallo de razonamiento:** es un error en 8 problemas. Puede venir de diferencias de cálculo entre motores; con una sola pasada no se sabe.
- VRAM máxima 7.46 GB, justo en el tope. Sin reinicios de GPU.
