# 01 · Conceptos (lo mínimo para entender las tablas)

## Velocidad: escribir y leer

- **Token:** el trozo de texto que maneja el modelo, más o menos una sílaba o una palabra corta. Aquí, 360 palabras en español ≈ 521 tokens.
- **Escribir** (generar, *decode*): cuántos tokens por segundo (**tok/s**) produce la respuesta. Lo que notas al chatear.
  Desde unos 10 tok/s se lee cómodo.
- **Leer** (*prefill*): a qué velocidad procesa lo que le das: tu pregunta, un documento o las instrucciones de las herramientas.
  Importa con textos largos. Un documento de 22 000 tokens tardó 21 s con un modelo pequeño y ~3 min con el grande.

## Memoria: VRAM y RAM

- **VRAM:** la memoria de la gráfica (8 GB aquí). Rápida. Si el modelo entero cabe en ella, va rápido.
- **RAM:** la memoria del PC (32 GB aquí). Más lenta para esto. Sirve para guardar lo que no cabe en la VRAM.
- **Contexto (ventana):** cuánto texto "recuerda" el modelo en una conversación (32k = 32 768 tokens). También ocupa VRAM
  (la *caché KV*), y por eso la VRAM sube a medida que la conversación crece.
- **Desborde:** si la VRAM se llena, el sistema empieza a usar la RAM a escondidas y todo va ~5 veces más lento.

## Tamaño y compresión

- **Parámetros (B = miles de millones):** el tamaño del modelo. Más parámetros suele significar más conocimiento, pero más memoria.
- **GGUF:** el formato de archivo de los modelos para llama.cpp.
- **Cuantización:** guardar cada número con menos bits para que el modelo ocupe menos. Los nombres indican los bits:
  - **Q5_K_M** (~5 bits): casi sin pérdida. La usamos en los modelos de 4-9B.
  - **IQ4_XS / IQ3_XXS** (~4 y ~3 bits): para meter modelos grandes. Por debajo de ~3 bits la calidad cae mucho.

## Denso contra MoE

- **Denso:** en cada token trabaja el modelo entero. Un 9B denso cabe en la GPU y va a ~40 tok/s. A partir de ~14B ya no cabe
  y baja a 4-8 tok/s.
- **MoE (mezcla de expertos):** el modelo está dividido en cientos de "expertos" pequeños, y en cada token solo trabajan unos pocos.
  **Qwen4 35B-A3B** tiene 35B en total, pero solo ~3B activos (8+1 de 256 expertos por capa).
  - El **conocimiento** depende del total (35B).
  - La **velocidad** depende de los activos (3B).
  - Por eso un modelo de 35B funciona en una tarjeta de 8 GB: los expertos que no caben se quedan en la RAM.
- **`n-cpu-moe`:** en llama.cpp, cuántas capas dejan sus expertos en la RAM. Más alto = menos VRAM y algo más lento. Ver la [guía 03](03-moe-en-8-gb.md).

## Censura: Heretic, abliterated, Unsloth y LoRA

- **Modelo oficial:** el que publica el fabricante. Trae sus rechazos ("no puedo ayudarte con eso").
- **Abliterated / Heretic:** versiones modificadas que quitan esos rechazos. En estas pruebas, **Heretic funcionó mejor**: las
  abliterated se quedaban en bucles con las herramientas.
- **Unsloth:** un equipo que **comprime** (cuantiza) los modelos oficiales con mucho cuidado ("UD" = Unsloth Dynamic). Cambia el
  tamaño, **no la censura**. El Qwen4 de Unsloth respondió 2 de 8 peticiones "censurables"; el Heretic, 7-8 de 8.
- **LoRA:** un parche pequeño (aquí 1.4 MB) que se aplica encima del modelo. La "escala" es la dosis: con Qwen4 Heretic V2, a
  **1.25** desaparecían los últimos rechazos en español sin efectos raros. La del autor era 1.5.

## Trucos de velocidad

- **MTP (decodificación especulativa):** un ayudante pequeño adivina el siguiente token y el modelo grande solo lo comprueba.
  Mismo texto, más rápido si acierta. Aquí, adivinar **1** token ganó (82-93 % de aciertos, +25-35 %); adivinar 3 fue **más lento**.
- **Lotes (`batch-size`/`ubatch-size` 2048):** leer el texto en trozos grandes. La lectura de Qwen pasó de 46 a 82-94 tok/s.

## Motores y "drivers"

- **Motor:** el programa que ejecuta el modelo: **llama.cpp**, **PolyStrata**, RustingStrata, colibri…
- **Vulkan:** una forma estándar de usar la GPU que funciona en casi todas las tarjetas. llama.cpp la usa aquí.
- **ROCm / HIP:** la plataforma de AMD para cálculo, el equivalente de CUDA en NVIDIA. Oficialmente **no** soporta la RX 5700 XT,
  pero hay paquetes que traen su propio ROCm compilado para ella (ver la [guía 04](04-polystrata-rocm-rdna1.md)).
- **RDNA1 (gfx1010):** la generación de la RX 5700 XT. Le faltan instrucciones que las gráficas nuevas usan para leer rápido
  (matrices cooperativas), y por eso con Vulkan la lectura tiene un techo.
- **Plantilla de chat:** cómo se le pasan los mensajes al modelo. Si está mal, un modelo bueno funciona mal: el primer Qwen3 8B
  venía sin ella.
