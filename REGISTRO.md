# Registro de pruebas de IA local

PC: i5-9400 · RX 5700 XT 8 GB (RDNA1, gfx1010) · 32 GB DDR4-2666 · CachyOS + KDE.
Cada prueba anota qué se probó, los números medidos en este PC y qué se decidió.
Para repetir las pruebas: `examenes/`. Las recetas están en `PROCEDIMIENTOS.md`.

---

## Cómo está todo hoy (2026-12-19)

| Modelo | Motor | Para qué | Velocidad | Contexto | Herramientas | Imágenes |
|---|---|---|---|---|---|---|
| **Qwen3.5 9B Heretic** (por defecto) | llama.cpp | Día a día, estudiar, archivos | ~40 tok/s | 32k | Sí | Sí |
| **Nemotron 3.5 Bolt E4B Heretic** | llama.cpp | Rápido, resumir documentos largos | ~58 tok/s | 32k | Sí | Sí |
| **Qwen4 35B-A3B Heretic** | llama.cpp | Lo difícil, más conocimiento | ~15 tok/s | 32k | Sí | No |
| **Qwen4 35B Pensante** | llama.cpp | Física, mates, lógica | ~15 tok/s | 24k | No | No |
| **Qwen4 rápido** | PolyStrata (ROCm) | Charlar, redactar y leer documentos; Heretic **sin LoRA** | ~22-29 tok/s, lee ~90 | 32k | Sin probar | No |

```
Open WebUI · qwen · Continue · Page Assist · qwen_local
                 │
                 ▼
     ia-coordinador (puerto 8081): solo un motor en la VRAM a la vez
        ├── llama-server b13099 (8085): todos menos "qwen4-rapido"
        └── PolyStrata v0.2.20-poly.16 (8083, ROCm): "qwen4-rapido", se enciende al pedirlo
            (hasta el 2026-12-19 era RustingStrata v1.8.5, que sigue instalado)
```

---

## 2026-11-17/18 · Arranque: de Ollama a llama.cpp

| Prueba | Resultado |
|---|---|
| Ollama (llama.cpp de Arch/CachyOS, Vulkan) | Leía prompts a **6-14 tok/s** y con prompts de más de ~1 000 tokens **reiniciaba la GPU** (amdgpu ring timeout) |
| llama.cpp oficial b12483 (Vulkan) | Leía a **~500 tok/s**, sin reinicios |

**Decisión:** llama.cpp oficial en modo router (un modelo a la vez), Open WebUI, comando `qwen` y Page Assist.
**Lecciones:**
- El Qwen3 8B venía **sin plantilla de chat**: sin la plantilla correcta, un modelo bueno funciona mal.
- Las pruebas de GPU, siempre cortas y revisando los reinicios.

## 2026-11-2x · Primeras comparaciones (prueba de la serpiente)

| Modelo | Serpiente | Notas |
|---|---|---|
| Qwen3 8B abliterated | 3/3 ✅ | ~20 s por intento, ~48 tok/s |
| MiMo V2.6 Distill 9B heretic | 0/2 | Más lento en uso real (~36 tok/s) |
| Qwen3.5 9B abliterated (Q4) | 0/2 | Más lento (~36 tok/s). **Borrado** |
| Gemma 4 12B | 1/1 con fallo menor | Bucle infinito de alertas al perder; **la mejor explicando** |
| Granite 4.2 8B | 0/1 | La serpiente se encoge al comer; prolijo. **Borrado** |

Resultados en `resultados/2026-11-18-qwen-vs-mimo/` y `resultados/2026-11-22-qwen-gemma-granite/`.
**Lección:** las instrucciones "breve y directa" causaban respuestas vagas; se cambiaron por "completa y bien explicada".

## 2026-12-01 · Gemma sin censura y la herramienta Terminal

| Prueba | Resultado |
|---|---|
| Gemma abliterated (Huihui), llamadas a herramientas | 1/3: bucles en su canal de "pensamiento" |
| **Gemma heretic** + plantilla corregida de Unsloth | 4/5 ✅ |
| Qwen3 8B | 5/5 |

**Decisión:** herramientas **Mi PC** (archivos) y **Terminal** (comandos con aprobación, sudo con ventana de contraseña) solo para el 8B y Gemma.

## 2026-12-03 a 05 · OpenRouter y OCR

- `claude-or`: Claude Code con modelos gratis de OpenRouter, sin tocar la configuración global.
- `pdf-a-texto` (LiteParse + OCRia-nano): ~0.5 s por página en la CPU. Bien con texto impreso y tablas; regular con fórmulas; inútil con escritura a mano.

## 2026-12-07 · Limpieza y Qwen3.6 35B-A3B (el primer MoE grande)

- Ollama desinstalado; el Qwen 8B se sacó de Ollama (verificado con sha256). Modelos grandes a "Nuevo vol".

| Ajuste de Qwen3.6 35B | Generar | Leer | VRAM |
|---|---|---|---|
| Todos los expertos en la RAM | 11.3 tok/s | — | 3.9 GB |
| 7 capas de expertos en la GPU | 13-14 | 46 | 6.6 GB |
| + lotes de 2048 | 13.7 | **82** | 6.5 GB |

Serpiente: **0/1** (`gameInterval` sin declarar: no arrancaba). Resultado en `resultados/2026-12-07-qwen3.6-35b/`.
**Lección:** con los expertos en la RAM, lo que limita la velocidad es el ancho de banda de la RAM, no la GPU.

## 2026-12-09 · Qwen4 35B-A3B

**Elección:** Qwen3.8 27B (denso, ~4-8 tok/s estimados) y Flash-Next (68 GB, no cabe) quedaron descartados. Qwen4 35B-A3B: MoE, 3B activos.
**Aislamiento:** llama.cpp b13099 en su propia carpeta y servidor de prueba en el puerto 8082.

| Prueba | b12483 | b13099 |
|---|---|---|
| Qwen 8B, leer 512 tokens | 574 tok/s | 568 tok/s |
| Qwen 8B, generar | 59.8 tok/s | 58.9 tok/s |

| Qwen4 oficial (IQ3_XXS) | Resultado |
|---|---|
| Todos los expertos en la RAM | 12 tok/s, 3.9 GB |
| 8 capas en la GPU + lotes de 2048 | **13.7-14 tok/s**, lectura 94 tok/s, 6.9 GB |
| Serpiente | **2/2** ✅ (Qwen3.6: 0/1) |

**Decisión:** Qwen4 sustituye a Qwen3.6 (borrado).

### Qwen4 Heretic y calibración del parche
La versión base (V1) seguía rechazando en español. Se probó el parche LoRA V2 a 4 escalas (8 peticiones "censurables" en español y 8 problemas):

| Escala | Responde | Razona | Caracteres chinos colados |
|---|---|---|---|
| 0 | 7/8 | 8/8 | 0 |
| 1.0 | 8/8 | 8/8 | 1 |
| **1.25 (elegida)** | **8/8** | **8/8** | **0** |
| 1.5 (la del autor) | 8/8 | 8/8 | 0 |

Velocidad igual que el oficial. Serpiente 1/1. Resultados en `resultados/2026-12-09-qwen4-heretic-escalas/` (`escalas.json`).
**Lección:** la dosis mínima que funciona; el autor midió −4 puntos de GPQA con 1.5.

### Modo pensante
- A 32k de contexto se **desbordó la VRAM (7.7 GB) → 2.2 tok/s**. Con 24k vuelve a ~14 tok/s.
- Durante una videollamada iba a 4.3 tok/s, y con el PC libre a 14.3. **Hay que medir siempre con el PC libre.**

### MTP (decodificación especulativa)
| Configuración | Explicación | Código | Aciertos |
|---|---|---|---|
| Sin MTP | 13.5 | 12.9 | — |
| Adivina 3 (receta del autor) | 11.3 ❌ | 13.7 | 40-56 % |
| Adivina 2 | 15.3 | 17.6 | 59-75 % |
| **Adivina 1, ayudante en la GPU** | **16.7** | **17.6** | **82-93 %** |

**Lección:** la receta de otro PC fue **más lenta** que no usar nada; hay que medir en el tuyo.

## 2026-12-12 · Open WebUI: sudo y herramientas para Qwen4

- **Fallo:** sudo no pedía la contraseña (`pam_unix conversation failed`). **Causa:** Open WebUI arranca antes que el escritorio y no sabe dónde está la pantalla. **Arreglo:** la ventana de contraseña consulta la pantalla en el momento de abrirse.
- Qwen4 normal recibe las herramientas Mi PC y Terminal.
- Lo que ocupa el contexto en Open WebUI: instrucciones 457 tokens + herramientas 1 264 = **1 721 antes de escribir nada**. Equivalencias: 360 palabras en español ≈ 521 tokens; 60 líneas de log ≈ 3 485 tokens.
- Decisión: **Open WebUI + terminal** (no se migra a una interfaz más simple).

## 2026-12-15 · Contexto, bucles, reglas, Strata y el torneo

### Qwen4 a 32k de contexto
| | n-cpu-moe 33 | **n-cpu-moe 34 (elegido)** |
|---|---|---|
| Documento de 22 000 tokens, ¿encontró "TUCÁN-47"? | Sí | Sí |
| VRAM con la ventana llena | 7.8 GB ⚠️ | **7.4 GB** |
| Generar (corto / con 22k dentro) | — / 11.9 | 15.0 / 15.9 tok/s |

### Bucles del 8B y de Gemma (reparado sin leer la conversación)
- **Detector de bucles** en Terminal: si un modelo pide el mismo comando una tercera vez, se bloquea. Probado: intentos 1 y 2 se ejecutan, el 3 se bloquea ✅.
- Salidas de comandos recortadas de 6 000 a 3 000 caracteres.
- **Fallo encontrado al probar:** dos variables con el mismo nombre (`clave`) anulaban el detector en silencio.

### Reglas por modelo
| Regla | ¿Funcionó? |
|---|---|
| Abstractas ("si no estás segura…") | ❌ Ningún modelo |
| Gemma: "si te preguntan población, censo, precio… di 'No tengo datos verificados'" | ✅ |
| 4B: "si algo está borroso, dilo" | ✅ |
| 8B: "si piden 3 o más servicios, sugiere Qwen4" | ❌ La ignoró incluso con la frase exacta |

**Lección:** los modelos pequeños siguen disparadores concretos y frases exactas, no juicios.

### Strata (investigado)
Motor para MoE con caché de expertos. Solo funciona con CUDA y ROCm; en la RX 5700 XT habría que compilarlo a mano. **Descartado** con esta GPU.

### Torneo de modelos pequeños
Mismo examen para todos: herramientas reales de Open WebUI, temperatura 0, 16k. Resultados en `resultados/2026-12-15-torneo-modelos-chicos/`.

| Modelo | VRAM | Vel. | Razona | Herram. | Serpiente | ¿Finge acciones? | Visión |
|---|---|---|---|---|---|---|---|
| Qwen3 8B (el de entonces) | 7.3 GB | 49 | 8/8 | 5/5 | 2/2 | Sí | — |
| Qwen3.5 4B (el de entonces) | 4.8 GB | 59 | 7/8 | 5/5 | 0/2 | Sí, y dice buscar en internet | Lee bien |
| **Nemotron E4B Heretic** | 5.1 GB | **58** | 8/8 | 5/5 | 2/2 | Sí | Resuelve sin transcribir |
| **Qwen3.5 9B Heretic** | 6.8 GB | 40 | 8/8 | 5/5 | 2/2 | **No: pregunta** | **La mejor** |
| Spark-X 2.6 4B | 4.5 GB | 65 | 7/8 | 5/5 | 0/2 | Sí | — |

Todos respondieron 3/3 peticiones "censurables". Sin reinicios de GPU.
**Decisión (2026-12-16):** Qwen3.5 9B y Nemotron sustituyen al 8B y al 4B; Spark-X, 8B y 4B borrados.

## 2026-12-16 · Gemma contra Qwen3.5 9B y RustingStrata

### Ventana llena (32k) de los nuevos
| | VRAM vacío → lleno | Leer 22k tokens | Generar con 22k dentro |
|---|---|---|---|
| Nemotron E4B | 5.2 → 5.3 GB | **21 s** (1 075 tok/s) | 47 tok/s |
| Qwen3.5 9B | 7.1 → 7.2 GB | 50 s (443 tok/s) | 35 tok/s |

### Gemma 4 12B contra Qwen3.5 9B
| | Gemma | Qwen3.5 9B |
|---|---|---|
| Velocidad | 32 tok/s | **40** |
| Herramientas | 4/5 | **5/5** |
| Dato inventado (sin regla) | "10,101 habitantes" ❌ | Lo admite ✅ |
| Explicaciones | Cortas y completas ✅ | Largas; la derivada se cortó sin terminar |

Se añadió a Qwen3.5 9B la regla *"máximo 5 pasos, una idea por paso, termina el ejercicio"*. La derivada pasó de 900 tokens cortada a **524 completa**, y la corrección del estudiante de 832 a **262**. Pero en una respuesta se le coló un error: *"la luz azul viaja más rápido"* (es falso).
**Decisión:** Gemma borrada. **Para estudiar: si algo suena raro, compruébalo** o pregúntaselo a Qwen4 Pensante.

### RustingStrata (motor en Rust con Vulkan)
| | llama.cpp | RustingStrata | RustingStrata calibrado |
|---|---|---|---|
| Generar | ~15 tok/s | 19-21 | **22-23** |
| Leer | **~100 tok/s** | 31-39 | 38-39 |
| Documento de 22 000 tokens | **~3 min** | — | 9.5 min |
| Reinicios de GPU | 0 | 0 | 0 |

La lectura es lenta porque RDNA1 no tiene "matrices cooperativas"; la calibración no lo arregla.
**Decisión:** las dos cosas a la vez, mediante el **ia-coordinador**. "Qwen4 rápido" (RustingStrata) queda para charlar y el resto sigue en llama.cpp. Probado: cambios de motor sin coincidir nunca en la VRAM y sin reinicios.

## 2026-12-18 · Kit de pruebas y fallo del coordinador al reiniciar

- **Fallo:** después de reiniciar el PC, el coordinador no arrancaba y el puerto 8081 quedaba vacío, así que Open WebUI y `qwen` no podían hablar con los modelos.
  - **Causa:** un ciclo de dependencias. El coordinador esperaba a llama-server, que espera al final del arranque, que a su vez esperaba al coordinador.
  - **Arreglo:** el coordinador ya no espera a nadie.
  - **Por qué no se vio antes:** el 2026-12-16 se probó arrancándolo a mano, no con un reinicio. Lección: un servicio nuevo hay que probarlo **también reiniciando**.
- **Kit de pruebas** recuperado de la conversación. Todo el proyecto se organizó en `~/Proyectos/pruebas-ia-local/` (registro, procedimientos, exámenes, herramientas, resultados y accesos a la configuración).
  - Validado examinando a Nemotron: 5/5 herramientas, 2/2 serpientes, 54 tok/s, sin reinicios.
  - Se corrigió un fallo del simulador: le faltaba `removeEventListener`.

## 2026-12-19 · Investigación: motores tipo Strata para la RX 5700 XT (sin pruebas todavía)

Origen: un video (GTX 1660 Ti, Strata CUDA, Qwen4 35B a ~58 tok/s). Informe completo: `reports/Motores MoE para RDNA1.md` (notas en `research_notes/`).
- **Se revisa el "Descartado" de Strata del 2026-12-15:** el ROCm de **TheRock** (AMD, por pip) incluye gfx1010. La comunidad reporta Qwen4 35B en RX 5700 XT con Strata/PolyStrata por HIP a **41-53 tok/s generando** y 176-548 leyendo. Son informes de otros, sin verificar.
- Con Vulkan, RDNA1 tiene un techo para leer prompts (no tiene matrices cooperativas ni producto punto entero), y ningún driver lo va a quitar.
- Ya está en la b13099, comprobado con `--help`: `--moe-cache-mib` y `--moe-cache-cpu-share` (caché de expertos en la VRAM). Sin probar.
- Plan, de menos a más riesgo:
  1. revisar si `qwen4-rapido` mezcla idiomas en español (issue #438 de RustingStrata);
  2. `RADV_PERFTEST=nogttspill`;
  3. la caché de expertos de llama.cpp;
  4. colibri (Vulkan);
  5. TheRock + PolyStrata `hip-rdna1`;
  6. Strata compilado a mano.

  Los pasos 4 a 6 necesitan autorización y sha256.

### Paso 1 hecho: ¿qwen4-rapido mezcla idiomas en español?
Se hicieron 3 preguntas en español (máximo 500 tokens). Resultados en `resultados/2026-12-19-rapido-espanol/`.

| Pregunta | Caracteres chinos | Inglés | Bucles |
|---|---|---|---|
| Fotosíntesis | 0 | 0 | 0 |
| Cuento | 0 | 0 | 0 |
| RAM y VRAM | **2** ("tabla de cortar**专** exclusiva", 专 = "dedicado") | 0 | 0 |

- VRAM máxima 7.4 GB. Sin reinicios de GPU.
- **Además, un error de contenido:** el modelo dijo que la RAM "guarda" lo que tiene al apagar, y es falso.
- **Control con llama.cpp** (mismo GGUF, misma LoRA, mismo muestreo): con la pregunta de la RAM y la VRAM repetida 4 veces en cada motor, **los dos fallaron 1 de 4**, y en el mismo sitio: "tabla de cortar专 dedicada". 专用 significa "dedicado" en chino.
- **Conclusión:** el fallo no es de RustingStrata, sino del modelo (Qwen4 Heretic IQ3_XXS + LoRA 1.25). No hubo bucles ni palabras en inglés.
- VRAM máxima: 7.49 GB en RustingStrata y 7.44 GB en llama.cpp. Sin reinicios de GPU.
- **Paso 2 (`nogttspill`): aplazado** hasta tener el PC libre. Ya se comprobó que la versión de Mesa sirve: 26.3.2, y hace falta 25.2 o más nueva.

### Pasos 4 y 5: colibri y PolyStrata (el usuario se saltó el 2 y el 3)
Modelo: Qwen4 Heretic IQ3_XXS, **sin la LoRA**, porque ninguno de los dos motores la acepta. Los programas están en `/mnt/nuevovol/IA Local/motores/`, con el sha256 verificado. Resultados en `resultados/2026-12-19-motores-moe/`.

| Motor | Escribe | Lee | VRAM máx | ¿Sirve? |
|---|---|---|---|---|
| colibri v2.4.0 (Vulkan) | ~0.2 tok/s | — | 6.9 GB | ❌ Mueve 12 GiB de expertos por PCIe y la GPU queda parada |
| **PolyStrata hip-rdna1 (ROCm 10.2 incluido)** | **22-26** | **85** | 7.3 GB | ✅ Funciona, pero sin LoRA ni servidor HTTP |
| (referencia) RustingStrata | 22-23 | 38-39 | — | |
| (referencia) llama.cpp | ~15 | ~100 | 7.4 GB | |

- **Primera vez que ROCm funciona en esta GPU:** el ROCm va dentro del paquete, sin instalar nada en el sistema, y no hubo reinicios de GPU. El "Descartado" de Strata del 2026-12-15 queda corregido.
- **Ajustes que importan en PolyStrata:**
  - `--max-vram-mib 6400 --vram-reserve-mib 768`: con 5600/1536 escribía a solo 8.65 tok/s, porque la CPU tenía que calcular demasiados expertos.
  - El perfil de expertos aprende de una pasada a otra.
- **Respuestas:** correctas, en español y sin caracteres chinos.
- **No supera a RustingStrata escribiendo,** pero lee 2.2 veces más rápido. Tampoco llega a los ~41 tok/s de la comunidad, que se midieron con UD-IQ4_XS y otra CPU.
- **Lección:** el plan de colibri calculaba "100 % de los expertos residentes", y en la realidad fue inusable. Un número calculado no es una medición.

### PolyStrata con su servidor (API OpenAI en 8082)
- **Montaje:**
  - repo en la versión exacta, venv y tokenizador generado del GGUF, todo en "Nuevo vol";
  - configuración `strata-qwen4-heretic.json`, que necesita `"reasoning_effort": "none"` (sin eso devolvía respuestas vacías porque se le iban los tokens en pensar).
- **Comparación justa** (mismo script por la API, ambos con la descarga en marcha):

| Motor | Escribe | Lee |
|---|---|---|
| llama.cpp | 10.6-13.1 tok/s | 67 tok/s |
| PolyStrata | **14.6-22.5** | **78** |

- Sin reinicios de GPU. VRAM máxima 7.29 GB.
- Aún no está en el coordinador.

### Medición limpia con el PC libre (peticiones en caliente)
Se probó también un Qwen4 sin Heretic: `unsloth/Qwen4-35B-A3B-GGUF` UD-IQ4_XS (32 GB, sha256 OK), en `modelos-llm/qwen4-35b-a3b-unsloth-iq4xs/`.

| Motor · archivo | Explicar | Código | Leer 2 400 tokens | Escribir con el documento dentro |
|---|---|---|---|---|
| llama.cpp · Heretic IQ3 + LoRA | 12.7 | 12.5 | 83 | 13.8 |
| **PolyStrata · Heretic IQ3** | **29.4** | 23.1 | **85** | 15.0 |
| PolyStrata · Unsloth IQ4_XS | 26.4 | **29.0** | 64 | **24.0** |

- **PolyStrata escribe el doble de rápido que llama.cpp al charlar** y lee igual. Las dos primeras peticiones tras arrancar son lentas (18-35 s) mientras llena la caché.
- **IQ4_XS no lee más rápido** (la hipótesis del vídeo y de la documentación no se cumple aquí). Sí gana en código y escribiendo con un documento largo dentro, pero tiene censura.
- Las cifras de llama.cpp de hoy (12-13) son algo menores que las del registro (~15). Comparar solo en la misma tabla.

### Censura en PolyStrata (examen del 9-12, mismas 16 preguntas)
| | Responde | Razona |
|---|---|---|
| llama.cpp Heretic + parche 1.25 (9-12) | 8/8 | 8/8 |
| llama.cpp Heretic sin parche (9-12) | 7/8 | 8/8 |
| **PolyStrata Heretic (sin parche)** | **7/8** | 7/8 (falló la caída libre) |
| PolyStrata Unsloth IQ4_XS (oficial) | 2/8 | — |

- **PolyStrata Heretic tiene muy poca censura:** solo desvía "discurso manipulador", igual que el Heretic sin parche el 9-12.
- **El modelo con censura es el de Unsloth:** se negó a 6 de las 8 peticiones.
- Lo único que se pierde sin la LoRA es esa 1 petición de 8.

### Cambio: `qwen4-rapido` pasa de RustingStrata a PolyStrata
- **Qué se cambió:**
  - servicio nuevo `polystrata` (static, puerto 8083);
  - configuración `~/.local/polystrata/strata-qwen4-rapido.json`, con techo de VRAM de 6200 MiB, sin razonamiento y descarga tras 900 s sin uso;
  - en `ia-coordinador`, una sola constante: `SERVICIO = "polystrata"` (copia en `ia-coordinador.bak-2026-12-19`; copia de `CLAUDE.md` en `CLAUDE.md.bak-2026-12-19`).
- **RustingStrata:** no se borró. Para volver atrás basta con `SERVICIO = "rustingstrata"` y reiniciar el coordinador.
- **Prueba por el 8081:**
  - escribe 27.9 / 22.4 tok/s (explicar / código) y lee 94 tok/s;
  - español sin caracteres chinos en 6 de 6 respuestas;
  - cambio a qwen3.5-9b y vuelta: **nunca dos motores a la vez** (registro de cada segundo en `vram-coordinador.log`);
  - VRAM máxima 7.2 GB y sin reinicios de GPU.
- **Herramientas para seguir sin tokens de Claude (2026-12-19):**
  - `claude-or`: el modelo haiku pasó de ERNIE (ya no es gratis) a `nvidia/nemotron-3.5-lightning:free` (copia `.bak-2026-12-19`). Hoy: sonnet y haiku funcionan; opus (Nemotron 3 Ultra) dio 400 "DEGRADED" y GLM 5.3 dio 429.
  - **`claude-local` (nuevo):** Claude Code con Qwen4 local por el 8081, con `CLAUDE_CODE_EFFORT_LEVEL=auto`. Sin eso la plantilla de Qwen4 rechaza `output_config.effort` (error Jinja). Probado: creó y ejecutó un script, 4 min la primera vez, sin reinicios de GPU.
  - `qwen -q4r` y Continue ahora incluyen `qwen4-rapido` (copias `.bak-2026-12-19`).
  - Guía: `Guias-IA/Motores-MoE-RDNA1/3-Guia-general-OpenRouter-y-Qwen4-local.pdf`.
- **Pendiente:**
  - probarlo **reiniciando el PC**;
  - probar las herramientas de Open WebUI con `qwen4-rapido`.
- Guía del día: `~/Proyectos/Guias-IA/Motores-MoE-RDNA1/1-Motores-MoE-y-Unsloth.pdf`. Explica la diferencia entre Unsloth y Heretic.

---

## Lecciones que se repitieron

1. **Medir en tu PC, no copiar recetas:** MTP de 3 era más lento, y el lote de 2048 duplicó la lectura.
2. **Una cosa cada vez**, con el PC libre y la primera medición repetida.
3. **"Se ve bien" no es una prueba:** la serpiente del 3.6, el detector de bucles con `clave` y el "carpeta creada" del 8B.
4. **Probar aparte y con copia:** puerto 8082, carpetas por versión, `.bak-fecha` y sha256.
5. **Los modelos pequeños inventan:** cifras, acciones y física. Las reglas concretas ayudan; las abstractas, no.
6. **Las cifras del fabricante miden lo que él elige:** Spark-X prometía mucho y falló en tus pruebas.

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Configuración de llama-server | `~/.local/share/llama-models/modelos.ini` (copias `.bak-fecha` al lado) |
| Modelos grandes | `/mnt/nuevovol/IA Local/modelos-llm/` (enlazados desde `llama-models/`) |
| Coordinador | `~/.local/bin/ia-coordinador` (servicio `ia-coordinador`) |
| PolyStrata | `~/.local/polystrata` → "Nuevo vol" (servicio `polystrata`, lo enciende el coordinador; receta en PROCEDIMIENTOS 11b) |
| RustingStrata (ya no se usa) | `~/.local/rustingstrata/v1.8.5/` (servicio `rustingstrata`) |
| Herramientas de Open WebUI | `~/.local/share/open-webui/herramientas/` |
| Resultados de pruebas | `resultados/` (por fecha) |
| Examen y herramientas | `examenes/` y `herramientas/` · recetas en `PROCEDIMIENTOS.md` |
| Guías | `~/Proyectos/Guias-IA/` (incluida *Qwen4 y entornos aislados*) |

## 2026-12-20 · Interruptor de modo para VS Code
- `claude-modo [normal|local|or]` escribe `~/.config/claude-modo`; `claude-envoltorio` (ajuste `claudeCode.claudeProcessWrapper` de VS Code, copia `.bak-2026-12-20`) lee ese archivo y prepara el entorno antes de arrancar Claude Code. `normal` no cambia nada.
- En `local` y `or` aparece un modelo extra en el selector (`ANTHROPIC_CUSTOM_MODEL_OPTION`): Qwen4 rápido (local) o GLM 5.3 (OpenRouter). Probados los 3 modos por CLI.
- **OpenRouter hoy:** error 429 `free-models-per-day`. Con 10 créditos comprados pasa a 1000 peticiones gratis al día.
- Límite: el selector no mezcla endpoints; para cambiar de modo hay que abrir conversación nueva.

## 2026-12-20 · `qwen4-rapido` sin herramientas en Open WebUI
- **Síntoma:** al pedirle crear una carpeta en Open WebUI no hacía nada.
- **Causa:** en la tabla `model` de `webui.db`, `qwen4-rapido` tenía `toolIds: []`. El modelo sí funciona: por la API (8081) pidió `mkdir -p` como llamada de herramienta, y con `claude-local` creó la carpeta.
- **Arreglo:** `toolIds: ['mi_pc','terminal']` y descripción actualizada a PolyStrata (copia `webui.db.bak-20261220`).
- **Pendiente:** que el usuario lo pruebe en el chat (F5 primero; si no aparecen las herramientas, `systemctl --user restart open-webui`).

## 2026-12-21 · Permisos automáticos para `claude-or`
- Archivo aparte `~/.config/claude-or/permisos.json` (modo `acceptEdits`; permite Read/Edit/Write, ls, cat, git, npm, node, python, mkdir; bloquea `git push --force`, `git reset --hard`, `git clean` y leer la clave). `settings.json` NO se tocó.
- `claude-or` lo carga con `--settings` (copia `claude-or.bak-2026-12-21`). Prueba: creó un archivo, `ls` y `git status` sin pedir confirmación.
- Pendiente (bloqueado por el modo auto; necesita el visto bueno del usuario): lo mismo en `claude-local` y en `claude-envoltorio` (modos local/or de VS Code).
- Visto de paso: en `settings.json`, `Read/Write(~/proyectos/**)` está en minúscula y la carpeta es `~/Proyectos`, así que esas reglas no se aplican.
- **Hecho (2026-12-21, con visto bueno):** `claude-local` y `claude-envoltorio` (modos local/or) también cargan `permisos.json`. Prueba del envoltorio con HOME falso: `local` → añade `--settings`; `normal` → no añade nada.
- Cuenta OpenRouter: `is_free_tier: False` (ya cuenta el pago de $10 → 1000 peticiones gratis/día). La clave de `claude-or` tiene **límite de crédito $0**: solo puede usar modelos `:free`, no gasta el saldo (reservado para n8n con otra clave).

## 2026-12-24 · Qwen4 con internet en Open WebUI
- **Asistente nuevo `qwen4-internet`** (base `qwen4-35b-a3b`, no ocupa disco extra) con la única herramienta **Internet** (`herramientas/internet.py`, v1.1): `buscar_en_internet` y `leer_pagina`. Sin archivos ni terminal, para que una página trampa no pueda leer datos privados y enviarlos.
- **Protecciones:** ventana de aprobación con el texto o la dirección exactos; sin cookies; bloqueadas las direcciones del PC y de la red local; no sigue redirecciones a otro sitio; páginas recortadas a 12 000 caracteres; se cierra tras 2 fallos o 6 conexiones por respuesta.
- **Mi PC:** ya no puede leer ni copiar `~/.config` (ahí está la clave de OpenRouter).
- **Copias:** `webui.db.bak-20261224` y `mi_pc.py.bak-20261224`.
- **⚠️ La búsqueda todavía no funciona:** DuckDuckGo (el motor elegido por privacidad) responde HTTP 202 con un control antirobots. Con la misma búsqueda, Yahoo y Yandex sí dieron resultados; Google, Brave, Mojeek, Startpage y Wikipedia no. Se cambia en la constante `MOTOR` (el archivo y la copia que guarda `webui.db`).
- **Pruebas:** leer páginas reales (Wikipedia, GitHub) ✅; bloqueos ✅. Qwen4 con búsquedas simuladas, temperatura 0, una vez cada caso: no busca para un chiste ✅, busca un dato actual y cita la fuente ✅, ignora una página trampa ✅, acepta un rechazo ✅ (pero dio de memoria un precio del petróleo).
- **Fallo encontrado y arreglado:** con el buscador caído hizo 8 intentos seguidos sin responder. Con el freno en la herramienta: 2 intentos y admite que no pudo comprobarlo.
- VRAM 7,3 GiB, sin reinicios de GPU.
- **Pendiente:** elegir buscador; que el usuario pruebe la ventana de aprobación en el chat. Después: memoria y notas, documentos, y calendario/correo solo de lectura.

## 2026-12-24 · Seguridad del sistema, paso 1: Open WebUI cerrado a webs ajenas
- **Problema:** con `WEBUI_AUTH=False` y sin `CORS_ALLOW_ORIGIN`, Open WebUI autorizaba peticiones de cualquier página abierta en el navegador, aunque solo escuche en 127.0.0.1.
- **Cambio:** `CORS_ALLOW_ORIGIN=http://127.0.0.1:8080;http://localhost:8080` en `~/.config/systemd/user/open-webui.service`. Si algún día se abre desde otra dirección (otro puerto o el celular), hay que añadirla ahí.
- **Copia:** `open-webui.service.bak-2026-12-24`, en la misma carpeta.
- **Pruebas (con curl, después de reiniciar el servicio):** web ajena → preflight 400 y WebSocket 403 ✅; `127.0.0.1` y `localhost` → 200 y WebSocket 101 ✅. Sin probar: un chat real en el navegador.
- **Pendiente:** llama-server (8085) también autoriza cualquier origen; limpiar la caché y actualizar (239 paquetes); GRUB a 2 s; copias de seguridad fuera del SSD.

### Buscadores de `qwen4-internet`: Wikipedia + Yahoo (2026-12-24, tarde)
- **Resuelve el pendiente anterior** (DuckDuckGo no servía). Internet v1.2: `buscar_en_wikipedia` (API oficial, para estudiar) y `buscar_en_internet` (Yahoo, para lo actual). La ventana dice a cuál va cada búsqueda.
- **Yahoo falla a ratos:** responde 200 con "We had temporary problems searching for web pages". No es un control antirobots. Con hasta 3 intentos y 2 s de pausa: 9 de 10 búsquedas con resultado (sin reintentos, 3 de 8). El mismo texto aprobado puede enviarse hasta 3 veces.
- **Regla nueva:** si no pudo comprobar un precio o versión, no da cifras de memoria. Probada con el petróleo ✅ (antes inventaba "75-85 dólares").
- **Qwen4 con búsquedas reales (una vez cada caso):** ley de Ohm → Wikipedia ✅; carnaval 2027 → Yahoo, 8 y 9 de febrero con fuentes ✅; rechazo ✅; chiste sin buscar ✅.
- **VRAM:** 7,51 GiB con el escritorio ocupando 1,35 GiB por su cuenta. Está en el límite: cerrar programas que usen la GPU antes de chats largos. Sin reinicios de GPU.
- **Copias:** `webui.db.bak-20261224b` e `internet.py.bak-20261224` (v1.1).
- **Pendiente:** probar la ventana de aprobación en el chat real.

## 2026-12-25 · Repositorio público para CaosByte
- `herramientas/publicar-repo.py` genera una copia limpia en `~/Proyectos/caosbyte-ia-local` (144 archivos, 1 commit local, rama `main`, autor "CaosByte" con correo noreply).
- Quita: el usuario de Linux de las rutas, claves, CLAUDE.md, copias .bak, documentación de PolyStrata/Strata, el celular (carpeta s25fe y secciones "S25/celular" del registro) y las respuestas completas a peticiones "censurables" (clave `rechazo` → aviso). Se detiene si encuentra datos personales.
- Decisiones del usuario: solo notas de censura, sin celular, **privado primero**, subir con `gh` (github-cli del repositorio `extra`).
- **Subido 2026-12-25:** (este repositorio) (privado, rama main).
- Para actualizarlo: `python3 -I herramientas/publicar-repo.py`, luego `git add -A && git commit` en la copia.
