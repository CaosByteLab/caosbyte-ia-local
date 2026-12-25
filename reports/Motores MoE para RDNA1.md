# ROCm reabre la puerta a Strata en RDNA1

La conclusión más importante es que **la decisión del REGISTRO del 2026-12-15 («Strata solo funciona con CUDA y ROCm: descartado con esta GPU») hay que revisarla**. ROCm, el software de AMD para programar la GPU, sí llega a la RX 5700 XT (gfx1010) gracias a **TheRock**, el nuevo sistema de compilación de AMD. Con él, varias personas ya ejecutan Strata y su fork PolyStrata en esta misma tarjeta. Con Qwen4 35B-A3B dicen sacar **unos 41-53 tok/s al generar y hasta ~550 tok/s al leer**: el doble de lo que hoy genera RustingStrata (22-23) y más de diez veces lo que lee (38-39). Son cifras de la comunidad, sin verificar en este PC, y el camino es experimental: hay que instalar unos 10 GB de ROCm y ejecutar binarios nuevos en un PC que ya se colgó una vez. Antes de eso hay dos pasos casi gratis. El primero es la **caché de expertos que ya trae tu llama-server b13099** (`--moe-cache-mib`, apagada por defecto). El segundo es **colibri**, un motor con Vulkan que no necesita ROCm. Para leer más rápido, en cambio, no hay ajuste de driver que valga: a RDNA1 le faltan las instrucciones de hardware que lo harían posible, así que solo un motor que funcione por HIP lo cambia. Al final hay una lista de pruebas ordenada de menos a más riesgo, con las reglas de seguridad del proyecto en cada paso.

## Strata gana generando por su caché de expertos, no por magia

Qwen4 35B-A3B es un modelo **MoE** («mezcla de expertos»): cada capa tiene muchos bloques pequeños llamados *expertos*, y para cada palabra solo se usan unos pocos. Los 35 000 millones de parámetros no caben en 8 GB de VRAM, así que la mayoría de los expertos vive en la RAM. Eso es lo que hace hoy tu `n-cpu-moe 34`: los expertos de 34 capas se quedan en la CPU. En la RAM las cuentas son más lentas, porque la DDR4-2666 tiene mucho menos ancho de banda que la VRAM.

Una **caché de expertos** aprovecha que algunos expertos se usan mucho más que otros. Guarda en la VRAM los «calientes» y deja el resto en la RAM. Cuando el modelo pide uno que no está (un *fallo de caché*), hay dos opciones: calcularlo en la CPU o subirlo a la GPU por el bus PCIe. Strata hace justo eso y reparte los fallos a la vez entre la CPU y el PCIe ([Strata #6787](https://github.com/Niko1221/Strata/issues/6787)).

Conviene separar dos velocidades que en el proyecto llamamos «generar» y «leer». **Generar** (*decode*) produce una palabra tras otra. Cada paso mueve poquísimo cálculo y muchos datos, así que manda el ancho de banda, y ahí la caché ayuda mucho. **Leer** (*prefill*) procesa el prompt entero de golpe, y ahí manda la potencia de cálculo de la GPU.

Esto explica por qué RustingStrata genera más rápido que llama.cpp pero lee mucho más lento. Para leer rápido, los motores usan **matrices cooperativas** (núcleos especiales para multiplicar matrices) y **producto punto entero** (*int dot*, una instrucción que multiplica y suma varios números pequeños de una vez). La guía de RADV de llama.cpp lo dice claro: el int dot **solo existe en Vega 20 o RDNA2 en adelante («the RX 5700 doesn't»)**, y las matrices cooperativas solo desde RDNA3 ([llama.cpp #23295](https://github.com/ggml-org/llama.cpp/discussions/23295)). Las novedades de Mesa 26.0 y 26.3 sobre matrices cooperativas son para hardware RDNA3 o posterior. No hay ninguna señal de que RADV vaya a imitarlas en RDNA1 ([Mesa 26.3.0](https://docs.mesa3d.org/relnotes/26.3.0.html)). Así que **ningún ajuste de driver arreglará los 38 tok/s de lectura de RustingStrata**.

Los motores que funcionan por HIP sí lo esquivan con un truco de software. Usan la secuencia «SDWA» de llama.cpp para imitar el producto punto que falta. Con ella, PolyStrata pasó de **206 a 451 tok/s de lectura** en una RX 5700 XT ([PolyStrata qwen4.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/models/qwen4.md)).

Lo único útil que queda en el driver es una variable de entorno, `RADV_PERFTEST=nogttspill` (con Mesa 25.2 o más nueva). Evita que el driver pase datos en silencio de la VRAM a la RAM (la zona «GTT»), que es lo que hunde la velocidad. La propia guía la recomienda «regardless», o sea, en todos los casos ([llama.cpp #23295](https://github.com/ggml-org/llama.cpp/discussions/23295)).

Hay un aviso importante. Las notas de Mesa 26.3.0 listan una regresión de RADV que **provoca timeouts de GPU en RDNA1** (detectada en un juego) ([Mesa 26.3.0](https://docs.mesa3d.org/relnotes/26.3.0.html)). Después de cada actualización de Mesa, mira `journalctl -k | grep 'ring .* timeout'` aunque no hayas tocado nada más.

## La RX 5700 XT sí llega a ROCm gracias a TheRock

**HIP** es el lenguaje con el que se programan las GPU de AMD (es el equivalente de CUDA en NVIDIA). **ROCm** es el paquete de AMD que lo hace funcionar: compilador, librerías y runtime. AMD nunca dio soporte oficial a gfx1010; según una reseña reciente, ni siquiera ROCm 10.2.0 lo incluye ([kextcache](https://kextcache.com/rx-5700-xt-local-llm-review/)). Por eso la conclusión anterior del proyecto era razonable.

Pero **TheRock** cambia el panorama. Su tabla de GPUs marca gfx1010 con ✅ en «Build Passing», «Sanity Tested» y «Release Ready». También avisa de que el proyecto «is not yet stable for production use» ([TheRock SUPPORTED_GPUS.md](https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md)). Además, publica paquetes `device-gfx1010` pensados para la RX 5700/XT ([TheRock RELEASES.md](https://github.com/ROCm/TheRock/blob/main/RELEASES.md)). Las dos cosas son ciertas a la vez: AMD compila y prueba lo básico para gfx1010, pero no lo incluye en su lista oficial. Hasta el antiguo proyecto comunitario ROCm-RDNA1 se archivó en febrero de 2026 y recomienda usar TheRock ([ROCm-RDNA1](https://github.com/TheTrustedComputer/ROCm-RDNA1)).

Con TheRock, los motores tipo Strata ya tienen camino:

| Motor | Qué ofrece para gfx1010 | Fuente |
|---|---|---|
| **PolyStrata** v0.2.20-poly.16 (17-dic) | **Binario precompilado `hip-rdna1` para Linux** (160 MB, sha256 `fafa89b68e37…3d736bb` según las notas de la versión). Si no encuentra ROCm 7 en el sistema, su instalador mete ROCm en un entorno virtual (`.venv`): **unos 10 GB, sin sudo** | [Release poly.16](https://github.com/simplexai-labs/PolyStrata/releases/tag/v0.2.20-poly.16); [INSTALL.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/INSTALL.md) |
| **Strata** v0.2.35 (19-dic) | No trae paquete para RDNA1. Hay que compilarlo a mano con `-DCMAKE_HIP_ARCHITECTURES=gfx1010` sobre los paquetes `gfx101X-dgpu` de TheRock (ROCm 7.14) | [OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md); [Release v0.2.35](https://github.com/Niko1221/Strata/releases/tag/v0.2.35) |
| **RustingStrata** (el que ya usas) | Tiene backend `--backend hip`, pero nadie ha publicado pruebas en gfx1010 | [RustingStrata #280](https://github.com/RustingStudio/RustingStrata/issues/280) |

Hay tres trampas que conviene conocer antes de empezar.

La primera: **no uses `HSA_OVERRIDE_GFX_VERSION=10.3.0`**, el truco que circula por foros para «hacer pasar» la tarjeta por una RDNA2. Solo cambia la etiqueta de la tarjeta, no el código que se ejecuta. En RDNA1 ese código trae instrucciones que la GPU no tiene ([localaimaster](https://localaimaster.com/blog/rocm-unsupported-gpu-hsa-override)). Hay usuarios de la 5700 XT que dicen que les «crasheó» la GPU ([ollama #2503](https://github.com/ollama/ollama/issues/2503)). En un PC que ya sufrió *ring timeouts*, es justo lo que hay que evitar.

La segunda: con ROCm 7.2.4 instalado en `/opt/rocm`, un programa compilado solo para gfx1010 da *segfault* (el programa se cae) al lanzar su primer cálculo en la GPU. El fallo sigue abierto ([ROCm/hip #3912](https://github.com/ROCm/hip/issues/3912)). Usa los paquetes de TheRock que indica cada motor, no el ROCm de la distribución.

La tercera: **ZLUDA** (CUDA traducido a AMD) dice soportar RDNA1, pero vuelve a ser un proyecto de fines de semana sin financiación ([wpnews](https://wpnews.pro/news/zluda-6-amds-cuda-alternative-loses-funding-again)). Además, también necesita ROCm debajo. Como Strata ya funciona por HIP directamente, ZLUDA solo añadiría otra capa que puede fallar.

Un apunte para no confundirse: **ROCm no acelera a llama.cpp en esta tarjeta.** Con un modelo de 35B repartido entre GPU y CPU, llama.cpp por HIP dio 16,8 tok/s frente a 17,4 por Vulkan ([rx5700xt-rocm](https://github.com/coryord15-ship-it/rx5700xt-rocm)). ROCm solo vale la pena como puerta de entrada a Strata y PolyStrata.

## Las cifras de 18 a 53 tok/s cuentan historias distintas

Las notas tienen números de Strata-HIP en la RX 5700 XT que parecen contradecirse. En realidad miden cosas distintas:

| Informe | Modelo | Máquina y versión | Generar | Leer |
|---|---|---|---|---|
| Strata, OLDER_GPUS.md y PR #3272 ([doc](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md); [PR #3272](https://github.com/Niko1221/Strata/pull/3272)) | **«Coder IQ1_M», no es Qwen4** | Ryzen 5 4600G, TheRock 7.10, motor 0.1.43 | 18-23 | 115-164 |
| Strata PR #9723 ([PR](https://github.com/Niko1221/Strata/pull/9723)) | **Qwen4 35B-A3B UD-IQ4_XS** | Ryzen 5 3600, 31 GB, Manjaro, ROCm 10.2.0, Strata 0.1.66 | **50,6** (53 en sesión de agente) | **512-548** (de 4K a 32K) |
| Strata #8250 ([issue](https://github.com/Niko1221/Strata/issues/8250)) | Qwen4 «Compact» en formato `.strata` | i7-11700K, 123 GB, Ubuntu, Strata 0.1.75 compilado | 41,5-43 | 176-180 |
| PolyStrata qwen4.md ([doc](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/models/qwen4.md)) | Qwen4 UD-IQ4_XS | Ryzen 5 3600X, 32 GB, **Windows** | 41,6 (27,9 con 160K de contexto) | 534-552 |

**Para Qwen4 valen las tres últimas filas: 41-53 tok/s generando.** La primera es otro modelo, «un MoE mucho mayor» del que solo cabían 607 de 12 288 expertos en VRAM. Tiene sentido que vaya más lento: con menos expertos guardados, hay más fallos de caché.

Las diferencias de lectura (de 176 a 548) tienen varias causas posibles. Cambian el formato del modelo (GGUF frente a `.strata` Compact), la versión del motor y el kernel que se usa para leer. Este último pesa mucho. En PolyStrata, cambiar solo ese kernel duplicó la lectura (de 206 a 451). Y en Strata, la **issue #8208** (5 de diciembre) cuenta que la versión 0.2.24 lee prompts **unas 3,3 veces más lento** que la 0.2.23 por un cambio en el kernel `dp4a_rdna1` ([PR #4855, que recoge la #8208](https://github.com/Niko1221/Strata/pull/4855)). En estos proyectos, una sola versión puede triplicar o dividir entre tres la lectura en RDNA1. Por eso hay que **fijar una versión concreta y medirla tú**.

Tu PC también es distinto. Tu i5-9400 va en una placa PCIe 3.0, con DDR4-2666. Los informes no dicen qué PCIe ni qué velocidad de RAM tenían, pero en un motor con caché de expertos cada fallo viaja por el bus o se calcula con la RAM. Así que lo normal es que quedes algo por debajo de ellos.

Tu modelo IQ3_XXS es más pequeño que el UD-IQ4_XS de esos informes. Eso juega a tu favor: caben más expertos en la VRAM. Por otro lado, ningún informe dice cuánta VRAM ocupó con la ventana llena, y tu regla de ~7,4 GB con el escritorio KDE encima es más estricta que la de ellos.

Una suposición mía, sin fuente: tu Qwen4 lleva la LoRA (1.25) que aplica llama.cpp al arrancar. Strata y PolyStrata quizá no sepan aplicarla, así que podrías necesitar un GGUF con la LoRA ya fusionada.

En resumen: **todas estas cifras son informes de la comunidad, sin verificar**. Varias PRs dicen haber sido escritas con Claude Code, y estos proyectos sacan casi una versión al día. Un rango honesto para este PC, si HIP funciona, sería **35-50 tok/s generando y 200-500 leyendo**. Con eso, un documento de 22 000 tokens pasaría de 9,5 minutos (RustingStrata) o ~3-4 minutos (llama.cpp) a entre 45 segundos y 2 minutos.

## Sin ROCm quedan dos atajos: la caché de llama.cpp y colibri

**Tu llama-server b13099 ya tiene caché de expertos**. Está comprobado en este PC: trae `--moe-cache-mib N` (por defecto 0, apagada) y `--moe-cache-cpu-share F`. Esta segunda opción decide qué parte de los fallos de caché se calcula en la CPU en vez de subirse a la GPU. Así que **esta prueba no necesita ningún programa nuevo**. Viene del PR #29887, que pasó a llama.cpp el 7 de octubre ([llama.cpp PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887)).

La idea es la misma que la de Strata: una caché en VRAM de los expertos más usados. Lo mejor que midieron fue con `-cmoe` (todos los expertos en CPU) más una caché grande. En NVIDIA dio de **1,6 a 2,2 veces más velocidad al generar** ([PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887)).

Para tu caso hay que bajar las expectativas, por cuatro razones:

1. **Solo actúa en lotes de 32 tokens o menos**, así que la lectura no cambia ([PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887)).
2. **En Vulkan tiene problemas.** En una RX 6900 XT, 8 000 MiB de caché tumbaron la carga por pasar del límite de tamaño de buffer. Con 2 048 MiB cargó, pero la caché parecía no hacer nada ([llama.cpp #30697](https://github.com/ggml-org/llama.cpp/issues/30697)).
3. **El propio autor admite que las subidas por lotes en Vulkan no están optimizadas** ([magica.com](https://magica.com/news/llama-cpp-gpu-cache-host-memory-moe-experts)).
4. **Tu caché será pequeña.** Con ~8 GB y 32k de contexto quedará en 1-2 GB, y tu PCIe 3.0 encarece cada fallo. Un cálculo del PR sitúa el punto de equilibrio en ~85 % de aciertos con PCIe 4.0 x8: por debajo de eso, subir los expertos cuesta más de lo que se gana.

Es una prueba corta y sin riesgo de software, pero lo más probable es que gane poco. Lo que no se sabe es si funciona junto con tu MTP (que genera de 2 en 2 tokens). En principio debería, porque eso son lotes de 2, pero nadie lo ha verificado.

El llama.cpp oficial **b13435** (17-dic) añade `--moe-cache-fit`, que elige el tamaño de la caché solo ([resumen en developersdigest](https://www.developersdigest.tech/blog/llama-cpp-moe-offload-n-cpu-moe-vs-moe-cache-2026)). Pero actualizar sí es un binario nuevo.

**colibri** (JustVugg, Apache-2.0) es el único motor independiente con **Vulkan para cualquier GPU** y caché de expertos. Guarda los expertos calientes en VRAM, los tibios en RAM y los fríos en NVMe. Además, **aprende de tu uso** cuáles dejar fijos en la VRAM, y tiene MTP ([colibri README](https://github.com/JustVugg/colibri)).

Desde la v2.4.0 (6 de diciembre) soporta Qwen4-35B-A3B. Publica sus binarios con `SHA256SUMS.txt`, y los de Linux están compilados para AVX2, que tu CPU tiene ([colibri releases](https://github.com/JustVugg/colibri/releases)). Sus 61-65 tok/s con Vulkan se midieron en una NVIDIA Blackwell de 24 GB. Limitada a 8 GB con `--vram 8`, bajó a 29-39 tok/s en esa misma tarjeta ([colibri releases](https://github.com/JustVugg/colibri/releases)). **Nadie lo ha probado en RDNA1**, y tampoco se sabe cómo lee prompts sin matrices cooperativas. Es la mejor apuesta si nunca quieres instalar ROCm.

El resto del ecosistema no sirve para esta GPU:

| Motor o ajuste | Por qué no sirve | Fuente |
|---|---|---|
| ik_llama.cpp | Solo CPU y CUDA; sus ramas de Vulkan no se han fusionado | [discusión #590](https://github.com/ikawrakow/ik_llama.cpp/discussions/590) |
| KTransformers | Su parte de GPU es solo CUDA o ROCm | [KTransformers](https://github.com/kvcache-ai/ktransformers) |
| fastllm | Su parte de GPU es solo CUDA o ROCm | [fastllm](https://github.com/ztxz16/fastllm/blob/master/README_EN.md) |
| PowerInfer | Solo sirve para modelos ReLU, no para Qwen | [PowerInfer](https://github.com/Tiiny-AI/PowerInfer) |
| Project Maya | No menciona RDNA1 | [README](https://github.com/mw00/project-maya/blob/main/README.md) |
| Atomic Engine | Solo CUDA y Metal | [atomic-engine](https://github.com/AtomicBot-ai/atomic-engine) |
| AmaFloat | Su Vulkan «aún no se ha ejecutado en hardware AMD» | [AmaFloat](https://github.com/AmaLS367/AmaFloat) |
| vulkan-moe-streaming | Su autor dice que no es para modelos que caben en la RAM, como el tuyo | [repo](https://github.com/akinauphill/vulkan-moe-streaming) |
| Port Vulkan de Strata | Probado en RDNA2, «not tested» en RX 5000. Su camino para GPUs sin matrices cooperativas usa una instrucción `dot` que Navi 10 (el chip de la RX 5700 XT) no tiene | [Strata #9123](https://github.com/Niko1221/Strata/issues/9123) |
| OpenCL | El backend OpenCL de llama.cpp está pensado para Adreno | [PR #10693](https://github.com/ggml-org/llama.cpp/pull/10693) |
| WebGPU | En AMD queda por debajo de Vulkan al generar | [arXiv 2605.20706](https://arxiv.org/abs/2605.20706) |

Tampoco hay nada nuevo para RDNA1 en RustingStrata: la v1.8.6 (17-dic) no trae nada para leer más rápido en Vulkan ([v1.8.6](https://github.com/RustingStudio/RustingStrata/releases/tag/v1.8.6)).

## Plan de pruebas: de cero riesgo a ROCm experimental

Estas reglas valen para **todas** las pruebas:

- Prueba con el PC libre, sin videollamadas.
- Descarga antes los modelos de llama-server (`POST 127.0.0.1:8085/models/unload`) y para `rustingstrata`. **Nunca dos motores en la VRAM a la vez.**
- Haz pruebas cortas, con `herramientas/vigilante-gpu.sh` en marcha.
- Entre paso y paso, ejecuta `journalctl -k | grep 'ring .* timeout'`.
- Comprueba que la VRAM **no pasa de ~7,4-7,5 GB con la ventana de 32k llena**: la GPU también dibuja el escritorio KDE.
- Anota cada resultado en `REGISTRO.md`.

| # | Qué probar | ¿Programa nuevo? | Riesgo | Qué esperar |
|---|---|---|---|---|
| 1 | Revisar el español de tu `qwen4-rapido` (issue #438) | No | Ninguno | Saber si tu motor rápido mezcla idiomas |
| 2 | `RADV_PERFTEST=nogttspill` en llama.cpp y en RustingStrata | No | Muy bajo | Velocidad más estable; nada de desborde silencioso |
| 3 | `--moe-cache-mib` y `--moe-cache-cpu-share` en llama.cpp b13099 | No | Bajo | Generar algo más rápido (o nada); la lectura no cambia |
| 4 | colibri v2.4.0 con Vulkan | Sí (binario) | Medio | Quizá más de 22 tok/s generando sin ROCm; la lectura es una incógnita |
| 5 | ROCm de TheRock en un `.venv` + PolyStrata `hip-rdna1` (y después RustingStrata `--backend hip`) | Sí (~10 GB + binario) | Alto | 35-50 generando, 200-500 leyendo, si arranca |
| 6 | Strata compilado a mano para gfx1010 | Sí (compilar desde el código) | El más alto | Parecido a la 5; solo si la 5 no funciona |

**1. Revisar tu qwen4-rapido.** La issue #438 de RustingStrata (abierta) dice que Qwen4-35B-A3B **«loops and mixes languages in Spanish on Vulkan»**, mientras llama.cpp funciona bien con el mismo GGUF. Se vio con GSQ-RCO IQ3_XXS en las versiones 1.8.2 y 1.8.4 ([RustingStrata #438](https://github.com/RustingStudio/RustingStrata/issues/438)). Es justo tu combinación: español, Vulkan, IQ3_XXS. Haz unas cuantas preguntas largas en español y fíjate en dos cosas: si se repite y si se le cuelan palabras en inglés o chino. No hace falta ningún programa nuevo, y saldrá bien en el vídeo si lo haces.

**2. `nogttspill`.** Es solo una variable de entorno, se puede quitar en cualquier momento y no hace falta descargar nada. Primero comprueba tu versión de Mesa (necesitas la 25.2 o más nueva). Después mide con y sin la variable usando `herramientas/comparar-llamacpp.sh`.

**3. La caché de llama.cpp.** Como `-cmoe` saca de la VRAM los expertos de las 6 capas que hoy viven en la GPU, ese espacio queda libre para la caché. Sube poco a poco:

- Empieza con `-cmoe` y `--moe-cache-mib 1024`, luego prueba 1536 y 2048. No pases de 2048: el issue #30697 muestra que en Vulkan los tamaños grandes revientan.
- Mira en el log que la caché está activa y cuántos aciertos tiene. El PR propone `-lv 4` para verlo.
- Prueba `--moe-cache-cpu-share` en 0 y en 0,5. Con PCIe 3.0, calcular parte de los fallos en la CPU puede salir más barato que subirlos.
- Repite con y sin MTP.

La prueba vale la pena solo si supera tus ~15 tok/s **con la ventana de 32k llena y la VRAM por debajo de 7,4 GB**.

**4. colibri.** Es un binario nuevo, así que antes necesitas la **autorización explícita** del usuario. Descárgalo con `herramientas/descargar.py` y verifícalo contra su `SHA256SUMS.txt`. Nada de `curl | sh`. Usa el GGUF que ya tienes en «Nuevo vol», sin copiarlo al disco del sistema. Arranca con `--vram 6` y sube a `--vram 7` solo si la VRAM total medida se queda por debajo de 7,4 GB. Las primeras pruebas, de pocos minutos y con el vigilante en marcha.

**5. TheRock + PolyStrata.** Es el paso con más premio y también con más riesgo. Necesitas autorización explícita dos veces: una para el runtime de ROCm y otra para el binario. El paquete `hip-rdna1` debe coincidir con el sha256 publicado (`fafa89b68e37517f683704c673847c533d576e163eb68409a888840a73d736bb`). El `.venv` de ROCm (~10 GB) va **en «Nuevo vol», nunca en el disco del sistema**: revisa a dónde apunta el instalador antes de dejarlo correr.

No uses el override 10.3.0 ni el ROCm de `/opt/rocm` (por el *segfault* de ROCm/hip #3912). Hay un dato que no tenemos: todos los informes de PolyStrata con una RX 5700 XT son de Windows. Nadie ha publicado que este paquete de Linux funcione, ni hay informes de cuelgues con TheRock en gfx1010, en un sentido ni en otro.

Empieza con prompts cortos y contexto pequeño. Sube a 32k solo después de comprobar que el journal no muestra timeouts. Confirma también que el motor deja limitar la VRAM: un motor de caché llena por diseño toda la VRAM que encuentra.

Si todo funciona, ese mismo ROCm permite probar RustingStrata con `--backend hip`. Un usuario de la issue #280 dice que con HIP la lectura mejora mucho frente a Vulkan ([#280](https://github.com/RustingStudio/RustingStrata/issues/280)).

**6. Strata a mano.** Compilar desde el código, con opciones experimentales (`STRATA_EXPERIMENTAL_GFX1010`, `ROCR_VISIBLE_DEVICES=0`) y la regresión de la #8208 en el aire. Déjalo solo para el caso de que PolyStrata no arranque, y compila con una versión fija.

## Conclusión

La investigación cambia la pregunta. Antes era «¿qué motor Vulkan se parece a Strata?», y la respuesta es casi ninguno. Ahora es «¿me atrevo a instalar ROCm de TheRock?», porque **en RDNA1 todo lo que lee rápido pasa por HIP**. Vulkan en esta tarjeta tiene un techo de hardware para leer prompts, y ningún motor ni driver lo va a romper.

La caché de llama.cpp y colibri pueden darte unos tok/s más al generar sin tocar el sistema. Pero solo el camino HIP promete a la vez generar al doble y leer como llama.cpp o mejor. Si se confirma, «qwen4-rapido» dejaría de ser «solo para charlar» y podría ocupar el sitio del Qwen4 de llama.cpp, aunque antes habría que resolver lo de la LoRA y las herramientas.

**Nota para el vídeo.** El resultado del vídeo, una GTX 1660 Ti de 6 GB con Strata por CUDA a unos 58-60 tok/s ([YouTube](https://www.youtube.com/watch?v=O0GKHdyq9Ho)), encaja con lo que cuenta la comunidad: estos motores de caché de expertos sacan 40-60 tok/s de Qwen4 35B en tarjetas viejas de 6-8 GB. Sirve como ejemplo de que la idea funciona en varias GPU antiguas, no solo en la RTX de turno. No esperes la misma cifra en la RX 5700 XT. En NVIDIA, Strata usa CUDA, su objetivo principal, con producto punto nativo; en gfx1010 tiene que imitarlo con la secuencia SDWA, sin afinar del todo. Por eso los mejores informes de la RX 5700 XT se quedan en 41-53.
