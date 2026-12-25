# 2026-12-19 · qwen4-rapido en español (issue #438 de RustingStrata)

- Motor: RustingStrata v1.8.5, Vulkan, Qwen4-35B-A3B-Heretic IQ3_XXS + LoRA 1.25 (servicio `rustingstrata`, por el coordinador 8081).
- Script: `prueba_espanol.py` (copia aquí). 3 preguntas en español, max_tokens 500, muestreo del servicio (temp 0.7).
- Archivos: `respuestas.json` (respuestas completas), `vram.log` (hora, VRAM MiB, % GPU cada 2 s).

| Pregunta | Tokens | Caracteres CJK | Inglés | Bucles |
|---|---|---|---|---|
| Fotosíntesis en 5 pasos | 382 | 0 | 0 | 0 |
| Cuento de 250 palabras | 376 | 0 | 0 | 0 |
| RAM frente a VRAM | 391 | **2** (`专` en "tabla de cortar专 exclusiva/dedicada") | 0 | 0 |

- **VRAM máxima:** 7 442 MiB. **Reinicios de GPU:** 0.
- **Además:** la respuesta 3 dice que lo que hay en la RAM "se guarda" al apagar, y eso es falso: la RAM se borra al apagar.

## Control con llama.cpp (b13099, mismo GGUF + LoRA 1.25, mismo muestreo)
`respuestas-llamacpp.json` (3 preguntas + RAM/VRAM ×3) y `respuestas-rapido-extra.json` (RAM/VRAM ×3 más en RustingStrata).

| Pregunta RAM/VRAM | Respuestas | Con caracteres chinos |
|---|---|---|
| RustingStrata (Vulkan) | 4 | 1 (`专` ×2 en "tabla de cortar专") |
| llama.cpp (Vulkan) | 4 | 1 (`专专` en "tabla de cortar专专 dedicada") |

- Fotosíntesis y cuento: 0 fallos en los dos motores. Sin bucles ni inglés en ningún caso.
- **Conclusión:** la fuga no es de RustingStrata (la issue #438 no se reproduce como fallo del motor). Es del modelo: Qwen4 Heretic IQ3_XXS + LoRA 1.25. Aparece justo cuando quiere decir "dedicado" (专用 en chino), con una frecuencia de ~1 de cada 4 respuestas a esa pregunta.
- **VRAM máxima:** RustingStrata 7 493 MiB y llama.cpp 7 437 MiB, con prompts cortos. **Reinicios de GPU:** 0.
