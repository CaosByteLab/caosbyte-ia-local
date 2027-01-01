# 09 · Del video al dato

Cada cifra del video, con su minuto, de dónde sale y cómo repetirla. Si algo del video no está en esta tabla, avísame en
[Issues](https://github.com/CaosByteLab/caosbyte-ia-local/issues).

**Cómo leerla:** «tok/s» son tokens por segundo. Lo medido en este PC sale del [REGISTRO](../REGISTRO.md), en la fecha indicada. Las cifras
dichas en el video están redondeadas.

## Lo que medí yo

| Minuto | Lo que se dice | El dato exacto | De dónde sale | Cómo repetirlo |
|---|---|---|---|---|
| 0:12 · 1:35 | 3 tokens por segundo, casi cinco minutos | 3,10 tok/s · 891 tokens en 4 min 47 s | [Captura de Ollama en Windows](../resultados/0-antes-ollama-windows/LEEME.md). Una sola respuesta | `ollama run qwen3.5:9b --verbose` |
| 2:28 | Leía a 10; con llama.cpp, a 500 | 6-14 y ~500 tok/s | REGISTRO, 2026-11-17/18 | [Guía 02](02-montar-llama-cpp.md) y `./medir.sh` |
| 2:42 | De 3 a unos 40 | 40,05 tok/s (Qwen3.5 9B Heretic, Q5_K_M) | [`qwen3.5-9b.json`](../resultados/2026-12-15-torneo-modelos-chicos/qwen3.5-9b.json), `espanol.tps` | `./medir.sh` |
| 3:30 | Iba a 14 y cayó a 2 | ~14 → 2,2 tok/s, con 7,7 GB de VRAM | REGISTRO, 2026-12-09 (Qwen4 pensante con 32k de contexto) | [Guía 03](03-moe-en-8-gb.md), paso 4 |
| 4:05 | Granite se rompe al comer | 0 de 1 | [Carpeta con el juego](../resultados/2026-11-22-qwen-gemma-granite/) | Abre el HTML en el navegador |
| 4:13 | Qwen 3.6 ni arrancó | `gameInterval is not defined` | [Carpeta con el juego](../resultados/2026-12-07-qwen3.6-35b/) | `node examenes/simulador-serpiente.js "JUEGO.html"` |
| 4:24 | Qwen 3 pequeño: tres de tres | 3 de 3 (8B abliterated) | [Dos](../resultados/2026-11-18-qwen-vs-mimo/) y [uno](../resultados/2026-11-22-qwen-gemma-granite/) | Abre los HTML |
| 4:39 | Gemma, a 32 | 32,1 tok/s (Gemma 4 12B) | [`gemma4-12b.json`](../resultados/2026-12-15-torneo-modelos-chicos/gemma4-12b.json), `espanol.tps` | [`examen.py`](../examenes/examen.py) |
| 4:48 | 10 101 habitantes en Vilcabamba | La respuesta completa está guardada | El mismo archivo, `dato_inventado` | [`examen.py`](../examenes/examen.py) |
| 6:20 | Qwen 4: unos 13, y la serpiente 2 de 2 | 13,5 tok/s sin ayudante | REGISTRO, 2026-12-09 · [juegos](../resultados/2026-12-09-qwen4-oficial/) | [Guía 03](03-moe-en-8-gb.md) |
| 6:52 · 7:08 | De 13 y medio a 11, y luego a casi 17 | 13,5 · 11,3 (adivina 3) · 16,7 (adivina 1) | REGISTRO, 2026-12-09 | [Guía 03](03-moe-en-8-gb.md#opcional-mtp-un-ayudante-que-adivina) |
| 7:24 | Con videollamada, menos de la tercera parte | 14,3 → 4,3 tok/s | REGISTRO, 2026-12-09 | `./medir.sh`, con y sin videollamada |
| 8:19 | El primero iba a 0,2 | ~0,2 tok/s (colibri v2.4.0) | [Motores MoE, 19-dic](../resultados/2026-12-19-motores-moe/LEEME.md) | No merece la pena |
| 8:46 | El de siempre, 13 | 12,7 tok/s | [`bench-llamacpp-limpio.json`](../resultados/2026-12-19-motores-moe/bench-llamacpp-limpio.json), `explicar-2` | [Guía 03](03-moe-en-8-gb.md) y `./medir.sh` |
| **8:55** | **Veintinueve** | **29,4 tok/s** | [`bench-heretic-limpio.json`](../resultados/2026-12-19-motores-moe/bench-heretic-limpio.json), `explicar-2` | [Guía 04](04-polystrata-rocm-rdna1.md) y `./medir.sh` |
| 9:11 | 23 programando y 15 con un documento | 23,1 y 15,0 tok/s | El mismo archivo, `codigo` y `leer-doc` | Igual |

## Lo que hay que saber del 29

- Es la **mejor marca**, con el PC libre y el motor ya «caliente». En esa misma serie, la pregunta anterior salió a **18,0** tok/s, porque PolyStrata
  todavía estaba aprendiendo qué dejar en la gráfica. llama.cpp dio 11,9 y 12,7 en las mismas dos preguntas.
- Se midió con `--max-vram-mib 6400`. Para el día a día se dejó en **6200**, porque con 6400 la memoria quedaba justo en el tope.
- No es una comparación de un solo cambio: llama.cpp llevaba un parche (LoRA) y el ayudante (MTP). PolyStrata no los usa.
- El modelo es **Qwen4 35B-A3B Heretic**, una versión modificada por la comunidad. Con el archivo IQ4_XS de Unsloth, PolyStrata dio 26,4
  explicando y 29,0 programando.
- Entre el 3 y el 29 cambiaron el sistema, el programa **y el modelo**. La gráfica, no.

## Lo que son cuentas, no mediciones

«Una página» son 360 palabras, unos 521 tokens. Su tiempo es una división: 521 ÷ velocidad.

| Velocidad | 2,2 | 3,1 | 13 | 29 | 40 |
|---|---|---|---|---|---|
| Una página | ~4 min | 2 min 48 s | 40 s | 18 s | 13 s |

Los «30 o 40 segundos» de 9:21 también son una cuenta: los 891 tokens de la captura, a 29 o a 23 tok/s.

## Lo que midieron otras personas

| Minuto | Dato | Quién |
|---|---|---|
| 9:55 | GTX 1660 Ti de 6 GB: 58 tok/s de media | [Red Stapler, en YouTube](https://www.youtube.com/watch?v=O0GKHdyq9Ho) |
| 10:08 | RTX 3060 de 12 GB: 68,3 tok/s, y 108,1 con el ayudante | [sudoingX, en GitHub](https://github.com/sudoingX/qwen4-35b-mtp) |
| 4:59 | Vilcabamba: 5516 habitantes | Censo de 2022, INEC (parroquia Vilcabamba, cantón Loja) |

Usan otros programas, archivos y PC. **No los he repetido aquí.**

## Los archivos exactos de los modelos

Comparados con los del PC de las pruebas el 31-dic-2026: la huella sha256 es la misma que la publicada.

| Modelo | Repositorio en Hugging Face | Archivo | Tamaño |
|---|---|---|---|
| Qwen4 35B-A3B Heretic | [synthetic0x/Qwen4-35B-A3B-Heretic-GGUF](https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF) | `Qwen4-35B-A3B-Heretic-IQ3_XXS.gguf` | 25,9 GB |
| └ ayudante (MTP) | el mismo | `mtp-Qwen4-35B-A3B-Heretic-Q4_K_M.gguf` | 1,3 GB |
| └ parche (LoRA) | el mismo | `Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf` | 1,4 MB |
| Qwen3.5 9B Heretic | [llmfan46/Qwen3.5-9B-Ultra-Uncensored-Heretic-GGUF](https://huggingface.co/llmfan46/Qwen3.5-9B-Ultra-Uncensored-Heretic-GGUF) | `Qwen3.5-9B-Ultra-Uncensored-Heretic-Q5_K_M.gguf` | 6,4 GB |
| Nemotron 3.5 Bolt E4B Heretic | [mradermacher/…-heretic-3-i1-GGUF](https://huggingface.co/mradermacher/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16-heretic-3-i1-GGUF) | `NVIDIA-Nemotron-3.5-Bolt-E4B-BF16-heretic-3.i1-Q5_K_M.gguf` | 5,7 GB |

Las versiones **Heretic** tienen quitados los rechazos del modelo original: contestan cosas que el oficial no contestaría. Si no lo
necesitas, usa las oficiales, que son las que instala [`instalar.sh`](../instalar.sh):
[Qwen3.5 9B](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF), [Qwen3.5 4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) y, para la receta del
MoE, [Qwen4 35B-A3B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF).
