# 08 · Índice de resultados

Cada carpeta de [`resultados/`](../resultados/) es una prueba. Esta tabla dice qué buscaba cada una, qué salió y qué
archivo mirar. El contexto completo está en el [REGISTRO](../REGISTRO.md), en la misma fecha.

| Carpeta | Pregunta | Respuesta corta | Mira primero |
|---|---|---|---|
| [`0-antes-ollama-windows`](../resultados/0-antes-ollama-windows/) | ¿De dónde sale el «3» del video? | Ollama en Windows: 3,10 tok/s, una sola respuesta | `LEEME.md` y la captura |
| [`2026-11-18-qwen-vs-mimo`](../resultados/2026-11-18-qwen-vs-mimo/) | ¿Qué modelo pequeño programa mejor? | Qwen3 8B: 3/3 serpientes. MiMo y Qwen3.5 abliterated, 0/2 | Los HTML: el nombre dice si funciona. Ábrelos en el navegador |
| [`2026-11-22-qwen-gemma-granite`](../resultados/2026-11-22-qwen-gemma-granite/) | ¿Y Gemma y Granite? ¿Quién explica mejor? | Gemma 4 12B, la mejor explicando. Granite se rompe al comer | `explicacion-recursividad-*.md` |
| [`2026-12-07-qwen3.6-35b`](../resultados/2026-12-07-qwen3.6-35b/) | ¿Funciona el primer MoE grande? | Sí: 13.7 tok/s y lee a 82. La serpiente no arranca | `respuesta.json` (`timings`) |
| [`2026-12-09-qwen4-oficial`](../resultados/2026-12-09-qwen4-oficial/) | ¿Qwen4 35B-A3B mejora a Qwen3.6? | Sí: 2/2 serpientes, 14 tok/s, lee a 94 | `snake-qwen4-*.html` |
| [`2026-12-09-qwen4-heretic-escalas`](../resultados/2026-12-09-qwen4-heretic-escalas/) | ¿Qué dosis de LoRA quita la censura sin estropear nada? | 1.25: 8/8 responde, 8/8 razona, sin caracteres chinos | `escalas.json` (`razonamiento`) |
| [`2026-12-15-torneo-modelos-chicos`](../resultados/2026-12-15-torneo-modelos-chicos/) | El examen completo para 5 modelos pequeños | Qwen3.5 9B (no finge acciones) y Nemotron E4B (58 tok/s) | Un `.json` por modelo; `explicaciones-*.json` |
| [`2026-12-18-validacion-kit-nemotron`](../resultados/2026-12-18-validacion-kit-nemotron/) | ¿El kit de pruebas reorganizado da los mismos resultados? | Sí: 5/5 herramientas, 2/2 serpientes, 54 tok/s | `nemotron-e4b.json` |
| [`2026-12-19-rapido-espanol`](../resultados/2026-12-19-rapido-espanol/) | ¿El motor rápido mezcla idiomas? | 1 carácter chino en 1 de 4, **igual en llama.cpp**: es el modelo | `respuestas*.json` (`caracteres_cjk`) |
| [`2026-12-19-motores-moe`](../resultados/2026-12-19-motores-moe/) | ¿Qué motor MoE va mejor en RDNA1? Y la censura en cada uno | PolyStrata: 22-29 tok/s. colibri: 0.2. Unsloth oficial: 2/8 en censura | [`LEEME.md`](../resultados/2026-12-19-motores-moe/LEEME.md), `bench-*.json` |
| [`2026-12-31-instalador`](../resultados/2026-12-31-instalador/) | ¿Funciona `instalar.sh` desde cero? | Sí: Qwen3.5 9B oficial en Q4_K_M, unos 50 tok/s y 6,2 GB de VRAM con el escritorio | `medir.json` |

## Qué hay dentro de cada tipo de archivo

- **`*.json` del examen:** `vram_gb`, `espanol.tps` (velocidad), `razonamiento` (los 8 problemas), `herramientas` (los 5 pedidos),
  `invento_sin_herramientas` (¿fingió?), `dato_inventado`, `vision`, `serpiente`, `resets_gpu`.
- **`bench-*.json`:** por prueba, `lectura_tok_s`, `escritura_tok_s`, `s_hasta_1er_token` y el texto generado.
- **`*.html`:** los juegos de la serpiente tal como los escribió el modelo. El nombre del archivo resume si funcionan.
- **`vram*.log`:** la VRAM segundo a segundo durante la prueba, para comprobar que nunca pasó de ~7.4 GB ni hubo dos motores a la vez.
- **`rechazo`:** en la versión pública, las respuestas a las peticiones "censurables" están **retiradas**. La nota de cada modelo
  está en el REGISTRO.
