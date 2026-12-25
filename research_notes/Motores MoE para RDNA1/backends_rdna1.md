# Backends / drivers / runtimes para sacar más rendimiento LLM (MoE) a una RX 5700 XT (RDNA1, gfx1010) en Linux — estado a diciembre 2026

Notas de investigación (19-dic-2026). Hardware objetivo: RX 5700 XT 8 GB, 448 GB/s, i5-9400 (plataforma PCIe 3.0), CachyOS kernel 7.3, Mesa RADV. Línea base del usuario: llama.cpp b13099 Vulkan, Qwen4 35B-A3B IQ3_XXS, n-cpu-moe 34 → ~15 tok/s decode, ~100 tok/s prefill; RustingStrata Vulkan → 22-23 decode, 38 prefill.

HALLAZGO CLAVE (contradice una premisa del encargo): **Strata NO es solo-CUDA.** Tiene camino HIP/ROCm, y en su documentación hay un procedimiento manual (no oficial) para gfx1010 con ruedas de TheRock, con resultados medidos en una RX 5700 XT. Ver Pregunta 1.

## 1. ROCm en gfx1010: estado real del soporte no oficial, y si un motor solo-ROCm (como Strata) es alcanzable

### Takeaway
AMD no da soporte oficial a gfx1010 en sus versiones de ROCm, pero **TheRock** (el sistema de compilación de ROCm de AMD) publica builds para gfx1010 / "gfx101X-dgpu", y su tabla dice "Release Ready". Con esas ruedas, la comunidad ya compiló y ejecutó **Strata (HIP) en una RX 5700 XT**: 18-23 tok/s de decode y 115-164 tok/s de prefill. El decode es parecido al de llama.cpp Vulkan del usuario y el prefill bastante mejor. `HSA_OVERRIDE_GFX_VERSION=10.3.0` NO es la vía: en RDNA1 provoca cuelgues por incompatibilidad del juego de instrucciones (ISA).

### Cited Findings
**Estado oficial frente a TheRock**
- El SUPPORTED_GPUS.md de TheRock lista gfx1010 por separado (Linux y Windows) con ✅ en "Build Passing", "Sanity Tested" y "Release Ready". Avisa de que "Build Passing" solo significa que se publica una rueda o tarball, y de que el proyecto "is still under active development and is not yet stable for production use". No detalla qué componentes (rocBLAS, MIOpen…) se prueban — [TheRock SUPPORTED_GPUS.md](https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md)
- La tabla de RELEASES.md de TheRock asocia "AMD Radeon RX 5700 / XT | gfx1010 | device-gfx1010". Hay ruedas de PyTorch del tipo `torch[device-gfx1010]` en `stable.repo.amd.com/rocm/whl-next/` y en un índice nightly (resumen del buscador; no abrí la página) — [TheRock RELEASES.md](https://github.com/ROCm/TheRock/blob/main/RELEASES.md); [gfx1010-tuned-rocblas](https://github.com/fekoester/gfx1010-tuned-rocblas)
- Las notas de ROCm 7.10.0 preview solo nombran tarjetas Radeon RX 7000; ninguna RDNA1 (resumen del buscador) — [ROCm 7.10.0 release notes](https://rocm.docs.amd.com/en/7.10.0-preview/about/release-notes.html)
- Kextcache (14-dic-2026) afirma que ROCm 10.2.0 (18-nov-2026) no soporta gfx1010, y que Ollama cerró la petición de gfx1010 en julio de 2026 como "not planned", remitiendo a Vulkan. **CONFLICTO**: "no soportado oficialmente" (AMD) frente a "Release Ready" (TheRock). Lo más probable es que ambas cosas sean ciertas: el target se compila y pasa pruebas básicas en TheRock, pero no figura en la matriz oficial de ROCm — [kextcache RX 5700 XT review](https://kextcache.com/rx-5700-xt-local-llm-review/)

**Limitaciones conocidas de ROCm en gfx1010**
- No hay flash attention ni memory-efficient attention compiladas para gfx1010. hipBLASLt no soporta gfx1010, así que PyTorch recurre a rocBLAS. rocBLAS no trae kernels afinados para gfx1010: la vía genérica es de 1,6× (fp32) a 4× (fp16) más lenta. Hay repos comunitarios de kernels afinados (resumen del buscador) — [fekoester/gfx1010-tuned-rocblas](https://github.com/fekoester/gfx1010-tuned-rocblas); [lgcyaxi/rocm-rdna-kernels](https://github.com/lgcyaxi/rocm-rdna-kernels)
- TheTrustedComputer/ROCm-RDNA1 (scripts de compilación de ROCm para RDNA1, con versiones 5.4.4, 6.3.3 y "Edge" para Arch) **se archivó el 9-feb-2026**. Sus autores recomiendan usar TheRock. Documentaban: hipBLASLt es una librería vacía ("dummy"); no hay flash attention porque Triton no soporta RDNA1; PyTorch 2.3.x está roto; y evitan el override 10.3.0 por "unpredictable behavior from mismatched instruction sets" — [ROCm-RDNA1](https://github.com/TheTrustedComputer/ROCm-RDNA1)
- coryord15-ship-it/rx5700xt-rocm (dic-2026; Ubuntu 24.04.5, ROCm 7.2.4, kernel 7.0):
  - La librería rocBLAS de serie no podía lanzar kernels en gfx1010 (el autor lo llama "fatbin wall"). Lo resolvió compilando rocBLAS desde las fuentes, con gfx1010 como target.
  - El runtime HIP de ROCm 7.2.4 da segfault al lanzar kernels si también está visible una GPU gfx1201. Se evita con `HIP_VISIBLE_DEVICES`.
  - Con llama.cpp HIP: Qwen2.5-0.5B → pp128 2368 t/s, tg32 342 t/s. Un modelo 35B repartido: **HIP 16,8 t/s frente a Vulkan 17,4 t/s**.
  - El MTP de llama.cpp falló (issue #34232 de llama.cpp, problema de llama.cpp y no de ROCm). No registró relojes ni consumo, así que la estabilidad no está documentada.
  - [rx5700xt-rocm](https://github.com/coryord15-ship-it/rx5700xt-rocm)
- Dato antiguo (enero de 2025, de un tercero): Llama 2 7B Q4_0 en una 5700 XT → Vulkan 439 pp / 70,1 tg; ROCm 354 / 67,6 — [kextcache](https://kextcache.com/rx-5700-xt-local-llm-review/)

**Override HSA_OVERRIDE_GFX_VERSION=10.3.0**
- RDNA1 (gfx1010) es otra generación de ISA distinta de gfx1030. El override solo cambia la cadena de arquitectura; no añade código objeto. Funciona con variantes de RDNA2 (gfx1031/1032), no con RDNA1: "Do not expect 10.3.0 to save an RDNA 1 card" — [localaimaster](https://localaimaster.com/blog/rocm-unsupported-gpu-hsa-override)
- Históricamente funcionaba con ROCm ≤5.2 y se rompió desde ROCm 5.3, porque el compilador emite instrucciones de RDNA2 que no existen en RDNA1 — [errorism.dev (espejo del issue de ROCm)](https://errorism.dev/issues/rocm-rocm-regression-in-rocm-53-and-newer-for-gfx1010)
- En el issue #2503 de Ollama, usuarios de 5700 XT dicen que el override 10.3.0 "caused my GPU to crash". Sin él, rocBLAS aborta porque no tiene TensileLibrary para gfx1010 — [ollama#2503](https://github.com/ollama/ollama/issues/2503)
- Fuente contradictoria (poco fiable): selfhost.directory dice que con 10.3.0 llama.cpp y Ollama "run fine" en la 5700 XT — [selfhost.directory](https://selfhost.directory/models/amd)
- ⚠ **RIESGO DE ESTABILIDAD**: el override en RDNA1 se asocia a cuelgues de GPU, relevante en un PC que ya sufrió "ring timeout". Evitarlo.

**Paquetes Arch / CachyOS**
- En el AUR existen `rocblas-gfx1010-backend`, `rocm-gfx101x-bin` (sustituye a rocblas/hipblas), `rocsparse-gfx1010` (antiguo, 5.6.1) y `python-pytorch-rocm-gfx1010`. `llama.cpp-hip` / `ggml-hip` permiten fijar `AMDGPU_TARGETS` (resumen del buscador; no comprobé si el `rocblas` oficial de Arch incluye gfx1010) — [AUR llama.cpp-hip](https://aur.archlinux.org/packages/llama.cpp-hip?O=0); [AUR python-pytorch-rocm-gfx1010](https://aur.archlinux.org/packages/python-pytorch-rocm-gfx1010); [AUR rocsparse-gfx1010](https://aur.archlinux.org/packages/rocsparse-gfx1010)

**Strata (Niko1221/Strata) en gfx1010 por HIP**
- docs/OLDER_GPUS.md: RDNA1 no tiene soporte oficial y el setup no compila motores para él.
  - Cómo se hace: compilar a mano con `-DCMAKE_HIP_ARCHITECTURES=gfx1010` sobre las ruedas `gfx101X-dgpu` de ROCm 7.14 (TheRock) y lanzar `terminal/serve/server.py` con una configuración. Si hay una iGPU AMD, poner `ROCR_VISIBLE_DEVICES=0`.
  - Banco de pruebas en una RX 5700 XT 8 GB con "Coder IQ1_M": prompt 115/144/149 tok/s y decode **18,0/20,3/23,3 tok/s** a 4K/16K/30K. Pasó 6 de 6 needle checks y mantuvo **607 de 12.288 expertos** en VRAM.
  - RDNA1 carece de dot4 con signo y usa la secuencia SDWA de llama.cpp; hay una opción `-DSTRATA_GFX1012_PORTABLE_DOT=ON`.
  - [OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md)
- PR #2283 / #3272 (Gedankenn, oct-nov 2026), cerrados sin fusionar:
  - El mantenedor no fusiona "benchmark-only PRs", y #2283 se cerró en un "tracker reset"; cerrar no significa rechazo.
  - Proponían que el setup aceptara gfx1010 con `STRATA_EXPERIMENTAL_GFX1010=1`.
  - Banco: Ryzen 5 4600G + 5700 XT, TheRock 7.10.0a20251120, motor 0.1.43.1, Coder IQ1_M, 32K, `--spec 4`, KV int8 → chat decode **18,0 tok/s** (rango 16,7-22,7), prefill **163,7 tok/s** a 4K.
  - No reportan cuelgues. El mantenedor confirma que el target del motor compila para gfx1010.
  - En Windows, un usuario logró compilar, pero `strata-device` no detectó la GPU.
  - [PR #2283](https://github.com/Niko1221/Strata/pull/2283); [PR #3272](https://github.com/Niko1221/Strata/pull/3272)
- PR #4855 (Keoian, abierto) usa la secuencia SDWA dp4a también en gfx1010; el código ya está en main (commit 3eb91676d).
  - En 2× RX 5700 XT con Qwen3.8-Flash-Next Q2_0, el decode subió de 22,38 a **28,77 tok/s (+28,5 %)**, con texto idéntico byte a byte en greedy.
  - El issue #8208 (5-dic) reporta que `dp4a_rdna1` en la versión 0.2.24 lee prompts unas 3,3× más lento que el asm SDWA de la 0.2.23: posible regresión reciente.
  - [PR #4855](https://github.com/Niko1221/Strata/pull/4855)

### Inferences
- **Strata sí es alcanzable en la 5700 XT por ROCm/TheRock**, sin override y sin traducción CUDA, pero es experimental: compilación manual, sin validar, y con una posible regresión de prefill en 0.2.24 (issue #8208).
  - Las cifras comunitarias (18-23 decode, 115-164 prefill) usan otro modelo ("Coder IQ1_M", un MoE mucho mayor) y no son comparables directamente con Qwen4 35B-A3B IQ3_XXS.
  - Aun así, sugieren que el prefill de Strata-HIP superaría claramente a RustingStrata-Vulkan (38) y probablemente a llama.cpp (100).
  - No se acercarán a los 58-60 tok/s de la GTX 16xx del vídeo: la vía CUDA de Strata en Turing tiene dp4a nativo y es su objetivo principal, mientras que gfx1010 usa emulación SDWA y está sin afinar.
- ROCm por HIP en llama.cpp no aporta ventaja de decode frente a Vulkan en esta tarjeta (16,8 frente a 17,4 t/s en 35B). Para llama.cpp, Vulkan sigue siendo lo sensato.
- Instalar ROCm de TheRock en CachyOS es un cambio grande en el sistema (riesgo: conflictos con paquetes de Arch). Las ruedas pip en un venv aislado son la forma menos invasiva. Las reglas del proyecto obligan a pedir autorización y verificar el sha256 antes de ejecutar binarios nuevos.

### Gaps
- No encontré reportes de "ring timeout" ni de reset con Strata-HIP o TheRock en gfx1010; tampoco garantías de lo contrario. Ningún reporte registró relojes ni consumo.
- No hay cifras de Strata-HIP en 5700 XT con Qwen4 35B-A3B en concreto.
- No sé si el `rocblas` oficial de Arch/CachyOS incluye kernels gfx1010.

## 2. ZLUDA (CUDA sobre AMD) en RDNA1

### Takeaway
ZLUDA soporta oficialmente "RDNA1 and newer". Su v6 (29-jun-2026) añadió MMA con "fallback" para RDNA1/RDNA2 y arreglos para llama.cpp, PyTorch y vLLM. Pero el proyecto volvió a quedarse sin financiación y pasó a ser un proyecto de fin de semana. No hay evidencia de que motores solo-CUDA (como Strata CUDA) funcionen por ZLUDA en gfx1010, y además Strata ya tiene vía HIP nativa, lo que vuelve a ZLUDA innecesario.

### Cited Findings
- La relanzada ZLUDA "will only support RDNA1 and newer non-server AMD GPUs" y se apoya en ROCm 6.1+ — [ZLUDA blog: third life](https://vosen.github.io/ZLUDA/blog/zludas-third-life/); [Phoronix](https://www.phoronix.com/news/ZLUDA-Third-Life)
- ZLUDA v6 (29-jun-2026): MMA "with fallback support" para RDNA1/RDNA2, integración con MIOpen, más compatibilidad con cuBLAS y arreglos para PyTorch, llama.cpp, vLLM y KataGo.
  - La financiación comercial terminó por tercera vez y el desarrollo es ahora un "weekend project".
  - La noticia no da cifras de rendimiento frente a ejecución nativa.
  - [wpnews](https://wpnews.pro/news/zluda-6-amds-cuda-alternative-loses-funding-again); notas primarias: [ZLUDA v6 release](https://github.com/vosen/ZLUDA/releases/tag/v6), [blog Q1-Q2 2026](https://vosen.github.io/ZLUDA/blog/zluda-update-q1q2-2026/) (no abiertas directamente)
- En ComfyUI-Zluda (issue #478, 20-nov-2026) el mantenedor recomienda a RDNA1-RDNA4 pasar a un fork basado en ROCm, porque en ZLUDA "there is very little to none that can be done here" — [ComfyUI-Zluda#478](https://github.com/patientx/ComfyUI-Zluda/issues/478)

### Inferences
- ZLUDA depende igualmente del runtime HIP/ROCm. Si gfx1010 ya necesita TheRock para funcionar, añadir ZLUDA solo suma otra capa de fallos.
- Para llama.cpp no tiene sentido, porque ya hay backends nativos (Vulkan y HIP).
- Las librerías tipo cuBLAS pasan a rocBLAS, que en gfx1010 tiene la limitación de Tensile descrita en la Pregunta 1.

### Gaps
- No encontré pruebas publicadas de ZLUDA ejecutando un motor LLM solo-CUDA en gfx1010, ni cifras de rendimiento.
- No sé si hubo versiones posteriores a v6.

## 3. Mesa RADV / Vulkan: cooperative matrix, producto escalar entero, AMDVLK

### Takeaway
RDNA1 **no tiene** ni matrices cooperativas por hardware ni producto escalar entero (int dot) en Vulkan. No hay indicios de que RADV vaya a emular VK_KHR_cooperative_matrix en gfx10. AMDVLK está discontinuado y RADV es el driver recomendado. Lo útil a nivel de driver es `RADV_PERFTEST=nogttspill` (Mesa ≥25.2) y vigilar el desborde a GTT.

### Cited Findings
- La guía de depuración RADV de llama.cpp (18-may-2026) dice:
  - int dot: "only supported on Vega 20 or RDNA2+ chips… the RX 5700 doesn't, and the RX 6700 does".
  - fp16 sí existe en RDNA1.
  - Matrix cores solo en RDNA3+; bf16 solo en RDNA4+.
  - Recomienda `RADV_PERFTEST=nogttspill` ("I recommend setting this flag regardless") con Mesa ≥25.2 y Vulkan ≥1.3, vigilar VRAM/GTT con `radeontop`, y `amdgpu.runpm=0` si la tarjeta se suspende.
  - [llama.cpp Discussion #23295](https://github.com/ggml-org/llama.cpp/discussions/23295)
- Mesa 26.0 (11-feb-2026): RADV añade reducciones de matrices cooperativas y operaciones por elemento. Mesa 26.3.0 (9-nov-2026): VK_EXT_cooperative_matrix_maintenance1 y mejoras en coopmat2. Todo esto es para hardware con WMMA (RDNA3+); no encontré nada sobre emular coopmat en RDNA1 — [Mesa 26.3.0 relnotes](https://docs.mesa3d.org/relnotes/26.3.0.html); [Mesa 26.0.0 relnotes](https://docs.mesa3d.org/relnotes/26.0.0.html)
- ⚠ Mesa 26.3.0 lista como problema conocido "[radv] Regression causes GPU timeouts in Final Fantasy XVI on RDNA1" (según el resumen del buscador de las notas de 26.3.0). Indica que hay timeouts específicos de RDNA1 en Mesa reciente — [Mesa 26.3.0 relnotes](https://docs.mesa3d.org/relnotes/26.3.0.html)
- RADV ganó soporte limitado de VK_NV_cooperative_matrix2 (Mesa 25.2) tras el DriConf `radv_cooperative_matrix2_nv`, pensado para FSR4 y RDNA3+ — [Phoronix](https://www.phoronix.com/news/RADV-Valve-Boost-Llama.cpp); [Phoronix NV coopmat2](https://www.phoronix.com/news/RADV-NV-Coperative-Matrix2)
- AMD discontinuó AMDVLK (sept-2025) y respalda RADV. Parches de Valve (Rhys Perry) mejoraron el prefill de llama.cpp en RADV en torno a un +13 % (medido en hardware reciente) — [HN: AMDVLK discontinued](https://news.ycombinator.com/item?id=45270087); [Phoronix RADV Valve](https://www.phoronix.com/news/RADV-Valve-Boost-Llama.cpp); [hardware-corner](https://www.hardware-corner.net/llama-cpp-amd-radv-vulkan-driver-update/)
- Kextcache (dic-2026) usó RADV de Mesa 26.1.6 en la 5700 XT. Vio un "ring comp_1.1.0 timeout" (la GPU se recuperó sin reiniciar) con Qwen3 14B Q4_K_M entero en GPU en b12445, y errores "device lost" con KV f16 a 32k. Flash attention on frente a off: <1,3 % de diferencia (nov) o +3-4 % (14-dic) — [kextcache](https://kextcache.com/rx-5700-xt-local-llm-review/)
- Cifras de referencia en la 5700 XT con Vulkan (dic-2026):
  - Llama 2 7B Q4_0: 689 pp / 72,2 tg (b12445, FA on).
  - Qwen3.5 9B Q4_K_M: 553 pp / 53,3 tg (b13171).
  - Qwen4 35B-A3B 2-bit: **18,2 tok/s** con 18 de 40 capas de expertos en CPU (resumen del buscador; la página no da cuantización ni prefill).
  - [kextcache](https://kextcache.com/rx-5700-xt-local-llm-review/); [kextcache Qwen 4](https://kextcache.com/qwen-4-local/)

### Inferences
- El cuello de botella de prefill de RustingStrata (38 tok/s, sin coopmat) no lo va a resolver el driver. RDNA1 no tiene WMMA ni int dot que exponer.
- Las ganancias de driver que quedan son menores: nogttspill, evitar el desborde a GTT y mantener Mesa al día.
- ⚠ Con kernel 7.3 + Mesa 26.3 hay timeouts conocidos en RDNA1 (en un juego). Conviene vigilar `journalctl -k | grep 'ring .* timeout'` tras actualizar Mesa.

### Gaps
- No encontré benchmarks que comparen versiones de Mesa (26.1 → 26.3) en RDNA1 para llama.cpp.
- No encontré ninguna merge request de Mesa que emule coopmat en gfx10.

## 4. Mejoras recientes de llama.cpp (Vulkan) relevantes para MoE con descarga a CPU

### Takeaway
La novedad importante es la **caché de expertos en GPU** (`--moe-cache-mib`, PR #29887, fusionado el 7-oct-2026). Hace en llama.cpp lo mismo que da ventaja a Strata: mantener en VRAM una caché LRU de los expertos "calientes" que viven en RAM. Es agnóstica del backend (probada en CUDA y HIP; en Vulkan solo hay una anécdota). El build del usuario (b13099, ~8-dic) ya debería incluirla. `--moe-cache-fit` (PR #34318, automático) llegó en b13435 (17-dic).

### Cited Findings
- PR #29887 "llama : add a GPU cache for MoE experts kept in host memory" (am17an), fusionado por ggerganov el 7-oct-2026 (es un port de la caché MoE de qvac-fabric):
  - Funcionamiento: MUL_MAT_ID sobre expertos en RAM se ejecuta en GPU desde una caché LRU, y solo se suben los fallos. Se activa con `--moe-cache-mib N` (por defecto 0).
  - **Solo se usa con lotes de ≤32 tokens**, así que el prefill apenas cambia.
  - Con `--fit` cuenta la caché. El mejor resultado llegó con `-cmoe` + caché grande. Tamaño inicial recomendado: ~10 % del tamaño total de expertos, más si sobra VRAM.
  - CUDA, Qwen3.8-Flash-Next Q4_0: RTX 4090 de 25,0 a 40,7 t/s (1,62×, 77 % de aciertos); RTX 5090 de 30,8 a 67,8 t/s (2,2×, 89 % de aciertos).
  - HIP (R9700, 24 GB de expertos): de 11,0 a 14,5 t/s con 8000 MiB (1,3×) y a 27,6 t/s con 16000 MiB.
  - Vulkan: un usuario con una segunda GPU Vulkan reportó que funciona, con ~+40 % de decode.
  - Advertencias: con poca VRAM la tasa de aciertos baja y subir fallos puede ser más lento que la CPU. Un cálculo teórico sitúa el punto de equilibrio en ~85 % de aciertos con PCIe 4.0 x8. En HIP, las subidas desde memoria mmap paginable podrían ser lentas.
  - [llama.cpp PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887)
- Seguimientos: PR #30112 (caché compartida entre varias GPU) y PR #34318 `--moe-cache-fit` desde b13435 (17-dic-2026). Datos de resumen del buscador, no verificados en el PR — [cloudmash](https://cloudmash.blog/posts/moe-expert-offload-lru-cache-consumer-gpu/); [developersdigest](https://www.developersdigest.tech/blog/llama-cpp-moe-offload-n-cpu-moe-vs-moe-cache-2026)
- RFC previo #24528 (jun-2026): caché híbrida de aciertos y fallos. Fork externo "FATE" (ongunm/llama-moe-cache) con prefetch predictivo; dice lograr 99,5 % de aciertos y 1,91× (afirmación del autor, sin verificar) — [Discussion #24528](https://github.com/ggml-org/llama.cpp/discussions/24528); [llama-moe-cache](https://github.com/ongunm/llama-moe-cache)
- Estrategias de offload en Vulkan:
  - Mantener `-ngl 99` y usar `--n-cpu-moe N` con el N mínimo que quepa.
  - Dejar que el asignador desborde a RAM fue más lento (5,6-6,6 frente a 13 tok/s).
  - En GPUs sin coopmat (Polaris), la FA de Vulkan no está acelerada: medir ambas opciones.
  - [Discussion #20765](https://github.com/ggml-org/llama.cpp/discussions/20765)
  - Rendimiento en forma de "V" según la profundidad de offload; `--fit on` por defecto en builds recientes — [aliteq](https://aliteq.com/n-cpu-moe-llama-cpp-what-it-actually-does)
  - En una iGPU UMA, `-ncmoe` fue 2× más lento que solo CPU (issue cerrado como not planned); no aplica a una dGPU — [issue #26876](https://github.com/ggml-org/llama.cpp/issues/26876)
- Regresiones: el issue #34640 (Windows, 14-dic) reportó una caída de 5-10× en la 5700 XT, pero el autor la **retiró** como ruido de relojes (variación de ~6× entre ejecuciones). Sigue en pie una regresión en la GTX 1660 SUPER (tg 35,3 → 6,6 t/s, b12966 → b13171, Windows). Linux/RADV no se probó — [llama.cpp#34640](https://github.com/ggml-org/llama.cpp/issues/34640)
- Ollama Vulkan en la 5700 XT: prefill ~13× más lento que llama.cpp upstream — [ollama#19747](https://github.com/ollama/ollama/issues/19747)
- MTP: crash de MTP en llama.cpp reportado como issue #34232 (en la configuración del repo rx5700xt-rocm) — [rx5700xt-rocm](https://github.com/coryord15-ship-it/rx5700xt-rocm)

### Inferences
- **La palanca más prometedora y de menor riesgo**: probar `--moe-cache-mib` en el llama.cpp Vulkan actual, ya instalado y sin binarios nuevos si b13099 lo incluye. Comprobar con `llama-server --help | grep moe-cache`.
  - Configuración posible: `-cmoe` o un `--n-cpu-moe` alto + caché de 1-2,5 GB, ajustando para no pasar de ~7,4 GB de VRAM. También se podría actualizar a ≥b13435 para `--moe-cache-fit`.
- Hay dos dudas que solo una medición resuelve:
  - El i5-9400 va en plataforma PCIe 3.0 (~12-13 GB/s reales); los fallos de caché cuestan más que en los bancos del PR.
  - Con ~8 GB de VRAM, la caché será pequeña frente al total de expertos de un 35B-A3B. La tasa de aciertos podría quedar por debajo del punto de equilibrio.
  - En la práctica: medir el hit rate con `-lv 4`.
- La caché solo actúa con lotes ≤32. MTP con n-max 1 (lotes de 2 tokens) es compatible en principio, pero no está verificado.
- No mejora el prefill (lotes grandes). Para prefill sigue mandando `-b/-ub` y el número de expertos en GPU.

### Gaps
- No hay benchmarks de `--moe-cache-mib` en Vulkan con una sola dGPU, ni en RDNA1.
- No encontré PRs específicos de mul_mat_id (mmid) para GPUs sin coopmat en 2026, ni el hilo del scoreboard de Vulkan con entradas MoE de RDNA1 (solo Llama 2 7B: 538 pp en una 5700 XT ajena).
- No verifiqué el estado de MTP para Qwen4 en llama.cpp upstream (el usuario ya lo usa en local).

## 5. Otros backends en RDNA1: OpenCL (rusticl), SYCL (AdaptiveCpp), WebGPU

### Takeaway
Ninguno aporta ventaja. El backend OpenCL de llama.cpp está orientado a Qualcomm Adreno, y sus kernels fallan al compilar en rusticl/AMD. WebGPU (LlamaWeb, investigación) queda por debajo de Vulkan en decode en AMD. No encontré nada de SYCL/AdaptiveCpp útil para RDNA1.

### Cited Findings
- El backend OpenCL de llama.cpp (PR #10693, dic-2024) está pensado para Adreno. Un usuario con rusticl en una RX 470 reporta que los kernels no compilan. Las reseñas de 2026 lo siguen describiendo como orientado a Adreno — [PR #10693](https://github.com/ggml-org/llama.cpp/pull/10693)
- El artículo LlamaWeb (arXiv 2605.20706, may-2026) presenta un backend WebGPU para llama.cpp:
  - En AMD, HIP siempre supera a WebGPU.
  - Vulkan es 3× más lento que WebGPU en prefill, pero supera incluso a HIP en decode (+38 % en q4_k_m).
  - La GPU AMD concreta no consta en el resumen.
  - [arXiv 2605.20706](https://arxiv.org/abs/2605.20706)

### Inferences
- Para decode MoE (limitado por ancho de banda y PCIe), Vulkan sigue siendo el mejor backend en gfx1010. HIP solo interesa como puerta de entrada a motores HIP (Strata).

### Gaps
- No busqué específicamente SYCL/AdaptiveCpp en gfx1010; no hay resultados citables.
- No hay cifras de WebGPU en RDNA1.
