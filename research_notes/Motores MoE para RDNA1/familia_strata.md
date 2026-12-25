# Familia Strata (motores MoE con caché de expertos) y su uso en una RX 5700 XT (gfx1010, RDNA1, 8 GB)

Investigado el 2026-12-19. Los datos de GitHub (estrellas, versiones, fechas) se leyeron por la API pública ese mismo día.
No se descargó ni ejecutó ningún binario. Casi todas las cifras de velocidad las publican los propios usuarios en issues o PRs:
son mediciones de la comunidad, no pruebas independientes. Varias PRs dicen haber sido escritas con Claude Code.

## 1. ¿Qué son Strata, Maya y PolyStrata? ¿Hay más miembros o forks?

### Takeaway
"Strata" (Niko1221) es el motor original y el más grande. PolyStrata es un fork muy activo que añade un segundo motor
(`strata-poly`) capaz de leer GGUF directamente. Project Maya es un proyecto aparte, del mismo estilo, que compila un motor
específico para cada modelo. RustingStrata es una reimplementación en Rust con Vulkan. Alrededor hay forks pequeños
(Atomic Engine, M-Strata, Strata-GLM/MiMo). Los tres principales soportan Qwen4-35B-A3B.

### Cited Findings
**Strata (Niko1221/Strata)**
- Licencia MIT, unas 66 200 estrellas, 3 007 issues abiertas, último push el 2026-12-19. Su descripción dice que funciona con
  hardware Intel, AMD, Nvidia y Apple. — [Repo](https://github.com/Niko1221/Strata)
- Última versión: v0.2.35 (2026-12-19). Sale casi una versión al día (v0.2.30 fue el 12-12). — [Releases](https://github.com/Niko1221/Strata/releases)
- Técnica principal: los expertos "calientes" se guardan en una caché de VRAM y el resto en RAM fijada (pinned). En cada capa,
  los fallos de caché se reparten a la vez entre la CPU y el bus PCIe. El código está en `engine/src/core/expert_cache.cpp`.
  El modelo para el que se diseñó es Qwen3.8-Flash-Next. — [Resultado de búsqueda que resume el repo e issue #6787](https://github.com/Niko1221/Strata/issues/6787)
- Paquetes de la v0.2.35: `strata-q4-lite` (Qwen4-35B-A3B) en HIP para halo, rx6000, rx7900 y rx9070 en Linux, y para
  rdna2, rdna3, rx9070 y strixpoint en Windows. Para Metal hay macOS arm64, y CUDA/SYCL existen para `nemochonk`.
  **No hay paquete para RDNA1 ni para Vulkan.** — [Release v0.2.35](https://github.com/Niko1221/Strata/releases/tag/v0.2.35)
- Backends: CUDA, HIP (ROCm), SYCL (Intel Arc) y Metal. El autor cerró como "not planned" la petición de Vulkan (#1214),
  porque CUDA, HIP y SYCL ya cubren las tarjetas. — [Issue #9123, que cita #1214](https://github.com/Niko1221/Strata/issues/9123)
- Para Qwen4 usa la geometría de compilación `q4_lite`, con sus propios niveles `.strata` (Compact y Ultra) y una tabla
  PLE/Engram. — [Issue #8250](https://github.com/Niko1221/Strata/issues/8250); [Issue #9123](https://github.com/Niko1221/Strata/issues/9123)
- "Route tail skip": el autor de Strata dice que sacrifica calidad por velocidad y que en Strata lo dejó en 0. — [PolyStrata issue #168](https://github.com/simplexai-labs/PolyStrata/issues/168)

**PolyStrata (simplexai-labs/PolyStrata)**
- Licencia MIT, unas 2 920 estrellas, 94 issues abiertas. Última versión: v0.2.20-poly.16 (2026-12-17). — [Repo](https://github.com/simplexai-labs/PolyStrata)
- Ejecuta Qwen3.8-Flash-Next con el motor de Strata y añade un segundo motor propio, `strata-poly`, que lee GGUF tal cual:
  Qwen3.6-35B-A3B, Gemma 4, GLM 5.3 Flash, DeepSeek V4 y otros. Ofrece una API compatible con OpenAI y con Anthropic. — [Repo](https://github.com/simplexai-labs/PolyStrata); [BACKENDS.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/BACKENDS.md)
- Qwen4-35B-A3B funciona en `strata-poly` (tiene documentación propia, `docs/models/qwen4.md`, y la release poly.16 está
  centrada en él). — [qwen4.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/models/qwen4.md); [Release poly.16](https://github.com/simplexai-labs/PolyStrata/releases/tag/v0.2.20-poly.16)
- Paquetes de poly.16: CUDA 13 (Linux y Windows), macOS arm64 (Metal) y **HIP para RDNA1, RDNA2, RDNA3, RDNA4 e iGPU, en Linux
  y en Windows**. El de Linux para RDNA1 es `strata-poly-linux-x64-hip-rdna1-9116f14677184588.tar.gz`, de 160 940 688 bytes,
  con sha256 `fafa89b68e37517f683704c673847c533d576e163eb68409a888840a73d736bb` según las notas de la versión.
  No hay paquete Vulkan. — [Release poly.16](https://github.com/simplexai-labs/PolyStrata/releases/tag/v0.2.20-poly.16)
- Contradicción: el FAQ dice que en AMD "no hay motor AMD listo, setup lo compila" y que se usa ROCm del sistema o de las
  wheels de AMD. Sin embargo, la release sí trae binarios HIP precompilados por arquitectura. El FAQ parece desactualizado. — [FAQ.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/FAQ.md)
- En Linux con AMD solo hace falta el driver amdgpu del kernel. Si no hay un ROCm 7 en el sistema, setup instala ROCm desde
  las wheels de AMD dentro de `terminal/.venv` (unos 10 GB, sin sudo). — [INSTALL.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/INSTALL.md)
- `STRATA_ROUTE_TAIL_SKIP` es opcional y está apagado por defecto: el motor lo trata como apagado si no está puesto desde la
  0.1.63, y setup escribe 0 desde la 0.2.17. Con skip en rango 7 coincide el 97.30 % del primer token. — [Resumen de búsqueda de FAQ/DETAILS](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/DETAILS.md); [issue #168](https://github.com/simplexai-labs/PolyStrata/issues/168)

**Project Maya (mw00/project-maya)**
- Licencia MIT en el repo, pero los motores de Qwen4 y Mistral 5 Nano usan la "Project Maya Attribution License 1.0".
  Unas 4 260 estrellas y 418 issues. Hoy salieron tres versiones: v1.2.30, v1.2.31 y v1.2.32 (2026-12-19). — [Repo](https://github.com/mw00/project-maya); [README](https://github.com/mw00/project-maya/blob/main/README.md)
- Compila un motor distinto para cada modelo; el de Qwen4 se llama `maya-qwen4moe`. Para Qwen4 recomienda su cuantización FITQ
  de 4.0 bpw (30.2 GB con la tabla n-gram), aunque también acepta GGUF de Unsloth y GSQ-RCO de ISTA-DASLab. Usa MTP y n-gram
  para el borrador. — [README](https://github.com/mw00/project-maya/blob/main/README.md)
- GPU: NVIDIA desde cc 7.0 (Pascal en modo experimental). En AMD: RX 7900, R9700/RX 9070 y Strix/Gorgon Halo; RX 6700 XT y
  6800/6900 "aún no validadas". También Intel Arc con SYCL/oneAPI y Metal solo para GLM. AMD requiere ROCm 7.
  **No menciona RDNA1.** — [README, "What you need"](https://github.com/mw00/project-maya/blob/main/README.md#what-you-need)
- Ejemplo de velocidad: con 3 Tesla P100, Qwen4 FITQ 4.0 bpw, decodifica a 56.3 tok/s y procesa el prompt de 8K a 219 tok/s
  (v1.2.22). — [Issue #1826](https://github.com/mw00/project-maya/issues/1826)

**RustingStrata (RustingStudio/RustingStrata)**
- Motor en Rust puro para GGUF. Unas 1 134 estrellas, 111 issues, licencia no detectada por GitHub (NOASSERTION).
  Backends: CUDA y Vulkan según su descripción, además de **HIP**: las notas de la v1.8.5 hablan de HIP y un mantenedor
  recomienda `--backend hip`. — [Repo](https://github.com/RustingStudio/RustingStrata); [v1.8.5](https://github.com/RustingStudio/RustingStrata/releases/tag/v1.8.5); [issue #280](https://github.com/RustingStudio/RustingStrata/issues/280)

**Forks y proyectos menores**
- **Atomic Engine (AtomicBot-ai/atomic-engine)**: fork de PolyStrata, MIT, unas 145 estrellas, versión atomic-v0.1.66-r8
  (2026-12-18). Dice ejecutar Qwen4 35B en 8 GB de VRAM y 16 GB de RAM, "hasta 3 veces más rápido que llama.cpp".
  El README solo documenta CUDA y Metal. Hay una PR de Vulkan, pero es para Android (#12). — [Repo](https://github.com/AtomicBot-ai/atomic-engine); [PR #12](https://github.com/AtomicBot-ai/atomic-engine/pull/12)
- **M-Strata (shift-f10/m-strata)**: fork multimotor construido sobre Strata. AGPL-3.0, 12 estrellas, último push el
  2026-11-14. — [Repo](https://github.com/shift-f10/m-strata)
- **Strata-GLM / Strata-MiMo (Indras-Mirror)**: motores de un solo modelo (GLM-5.3-Flash y MiMo) para GPUs de 24 GB.
  Strata-GLM tiene 11 estrellas y su último push fue el 2026-10-10. — [Strata-GLM](https://github.com/Indras-Mirror/Strata-GLM); [Strata-MiMo](https://github.com/Indras-Mirror/Strata-MiMo)
- **TravT/desktop-strata-moe**: un despliegue casero (homelab), no un motor nuevo. — [Repo](https://github.com/TravT/desktop-strata-moe)
- **Cintu07/strata**: otro proyecto que solo comparte el nombre. Investiga cómo ejecutar MoE desde NVMe; 0 estrellas. — [Repo](https://github.com/Cintu07/strata)

### Inferences
- Para Qwen4-35B-A3B en una GPU AMD, los candidatos reales son Strata (`q4_lite`), PolyStrata (`strata-poly`) y RustingStrata.
  Maya no lista RDNA1 y Atomic Engine no tiene ruta para AMD.
- Estos proyectos publican varias versiones por semana con PRs generadas por agentes. Las cifras cambian de una versión a
  otra, así que conviene fijar una versión concreta y medirla uno mismo.

### Gaps
- No se leyó la descripción ni los comentarios del vídeo de YouTube.
- No se verificó la licencia exacta de RustingStrata (GitHub muestra NOASSERTION).
- Una PR de PolyStrata menciona "radiance (rkcth/radiance, Apache-2.0)" como fuente de ideas para RDNA1. No se investigó qué es.

## 2. ¿Alguno tiene backend Vulkan o soporte para RDNA1/gfx1010? ¿Hay issues sobre la RX 5700?

### Takeaway
La gran sorpresa: **la RX 5700 XT sí funciona por HIP/ROCm** en Strata y PolyStrata. Lo consiguen con el ROCm "TheRock" de AMD,
que se instala desde wheels de pip y tiene paquetes para gfx1010, no con el ROCm clásico de la distribución. PolyStrata
incluso publica un binario HIP para RDNA1 en Linux. Ninguno de los tres motores grandes tiene Vulkan oficial. Hay un port
Vulkan de Strata en una rama ajena, pero solo se probó en RDNA2 o superior.

### Cited Findings
**ROCm en gfx1010**
- El RELEASES.md de TheRock (ROCm/TheRock) incluye "AMD Radeon RX 5700 / XT, gfx1010, `device-gfx1010`" en su tabla de
  paquetes. — [TheRock RELEASES.md](https://github.com/ROCm/TheRock/blob/main/RELEASES.md)
- Problema conocido: con ROCm 7.2.4 de `/opt/rocm` (Ubuntu), lanzar un kernel da segfault si el fatbin solo contiene código
  gfx1010. Añadir el código de otra arquitectura lo evita. La issue sigue abierta. — [ROCm/hip #3912](https://github.com/ROCm/hip/issues/3912)
- ROCm 7.2.4 de serie no trae la librería Tensile de hipBLASLt para gfx1010, y rocBLAS tampoco tiene ajustes para gfx1010.
  Hay PRs abiertas para añadirlos. — [rocm-libraries #17745](https://github.com/ROCm/rocm-libraries/issues/17745); [PR #18065](https://github.com/ROCm/rocm-libraries/pull/18065)

**Strata en gfx1010**
- En OLDER_GPUS.md: "RX 5700 XT (RDNA1), gfx1010: se compila a mano con `-DCMAKE_HIP_ARCHITECTURES=gfx1010` sobre las wheels
  `gfx101X-dgpu` de ROCm 7.14. Si el PC también tiene una iGPU de AMD, necesita `ROCR_VISIBLE_DEVICES=0`." Una RX 5600 de 6 GB
  deja unos 50 huecos para expertos. — [OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md)
- El instalador (setup) todavía no ofrece gfx1010. Hay una PR abierta (#3272) que añade la opción `STRATA_EXPERIMENTAL_GFX1010=1`. — [PR #4855](https://github.com/Niko1221/Strata/pull/4855)
- RDNA1 no tiene instrucciones de producto punto ("dot"). Strata usa en su lugar la secuencia SDWA de llama.cpp para `__dp4a`
  (cambio comunitario #4855, activado por defecto con `STRATA_AMD_COMMUNITY_TUNING`). Con 2 RX 5700 XT y Qwen3.8-Flash-Next Q2_0,
  la decodificación pasó de 22.38 a 28.77 tok/s. — [AMD_HIP.md](https://github.com/Niko1221/Strata/blob/main/docs/AMD_HIP.md); [PR #4855](https://github.com/Niko1221/Strata/pull/4855)
- Hay PRs abiertas para que compile y vaya más rápido en gfx1010: #8575 (sin `sdot4`, y "gfx1010 still doesn't run these
  kernels"), #8576 (`v_sad_u8`, −6 a −12 % de tiempo por matmul), #8488 y #8785. — [#8575](https://github.com/Niko1221/Strata/pull/8575); [#8576](https://github.com/Niko1221/Strata/pull/8576); [#8488](https://github.com/Niko1221/Strata/pull/8488); [#8785](https://github.com/Niko1221/Strata/pull/8785)

**PolyStrata en gfx1010**
- La documentación de Qwen4 tiene una sección "RX 5700 / 5700 XT (gfx1010)". Los productos cuantizados del prompt usan el cuerpo
  int8 de RDNA2 con la secuencia SDWA, y el prompt pasó de 206 a 451 tok/s. — [qwen4.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/models/qwen4.md)
- Muchas PRs dedicadas a gfx1010: #510, #514, #515, #532/#543 (prompt ×2.2), #533 (Q4_K ×1.4), #539/#546, #540/#547 y #733
  (reducciones con DPP). En GitHub aparecen cerradas sin fusionar, pero el texto de #543 está en la documentación de main.
  Parece que el mantenedor las integra por su cuenta ("26 integrated community/team PRs"). — [#543](https://github.com/simplexai-labs/PolyStrata/pull/543); [#733](https://github.com/simplexai-labs/PolyStrata/pull/733); [Release poly.16](https://github.com/simplexai-labs/PolyStrata/releases/tag/v0.2.20-poly.16)
- Hay paquetes `hip-rdna1` para Linux y Windows en poly.16 (ver la sección 1). — [Release poly.16](https://github.com/simplexai-labs/PolyStrata/releases/tag/v0.2.20-poly.16)

**Vulkan**
- **Port Vulkan de Strata** (propuesta #9123, rama `Tomte-Fan:Strata:engine/vulkan-rdna`, 29 commits): compila el motor de Strata
  sobre Mesa RADV, sin ROCm. Funciona con Qwen4-35B-A3B en GGUF (UD-Q4_K_XL, UD-IQ4_XS, GSQ-RCO-Q3_K_XL/IQ2_S), con MTP y DFlash2.
  No lee el formato `.strata`. En la RX 6900 XT (sin matrices cooperativas) pasan 34 de 36 pruebas; las 2 que necesitan matrix
  cores se omiten. Para los productos densos usa `v_dot2_f32_f16` mediante `VK_VALVE_shader_mixed_float_dot_product`.
  **"Not tested: ... RX 5000 and older cards"**. Es solo una propuesta y no está fusionada. — [Issue #9123](https://github.com/Niko1221/Strata/issues/9123); [Rama](https://github.com/Niko1221/Strata/compare/main...Tomte-Fan:Strata:engine/vulkan-rdna)
- Maya: la petición de Vulkan para AMD (#1287) sigue abierta. Hoy solo ofrece HIP para AMD. — [Maya #1287](https://github.com/mw00/project-maya/issues/1287)
- PolyStrata: no tiene issues de Vulkan; para Intel usa SYCL (#398). — [#398](https://github.com/simplexai-labs/PolyStrata/issues/398)

### Inferences
- La nota del REGISTRO "ROCm no funciona en la RX 5700 XT" probablemente se refiere al ROCm de la distribución o a la compilación
  ROCm de llama.cpp. Al menos tres personas usan HIP en una RX 5700 XT con wheels de TheRock o con ROCm 7.2/10.2, en Ubuntu,
  Manjaro y Windows. Vale la pena volver a revisar esa conclusión, con cuidado: hay un segfault conocido en ROCm 7.2.4 para
  gfx1010.
- Es poco probable que el port Vulkan de Strata vaya bien en gfx1010. Su ruta para GPUs sin matrices cooperativas depende de
  `v_dot2_f32_f16`, y según la PR #8576 Navi 10 no tiene instrucciones dot. Esto no está verificado.
- Probar HIP en este PC choca con las reglas del proyecto: binario nuevo (pedir autorización y verificar sha256), unos 10 GB de
  ROCm en un venv (nunca en el disco del sistema), y un PC que ya se colgó una vez. Hay que hacer pruebas cortas con el vigilante.

### Gaps
- No se sabe si el binario `hip-rdna1` de PolyStrata trae su propio runtime de ROCm o necesita las wheels de TheRock.
- No se comprobó si alguien ejecuta el paquete precompilado `hip-rdna1` de PolyStrata en Linux. Los informes de PolyStrata con
  RX 5700 XT son en Windows.
- No se sabe si la issue de ROCm/hip #3912 afecta a los binarios de Strata/PolyStrata (podrían incluir varias arquitecturas).

## 3. RustingStrata después de v1.8.5: ¿mejoras de prefill en Vulkan sin matrices cooperativas o arreglos para RDNA1?

### Takeaway
Solo hay una versión nueva, la v1.8.6 (2026-12-17). No trae nada para el prefill en Vulkan sin matrices cooperativas ni para
RDNA1. Hay PRs abiertas que podrían ayudar indirectamente. Además, hay una issue abierta sobre bucles y mezcla de idiomas
**en español** con Qwen4 GSQ-RCO IQ3_XXS en Vulkan, que es justo el caso del usuario.

### Cited Findings
- v1.8.6 (2026-12-17): DeepSeek-V4.1-Flash-1214, caché KV Q5 (`--kv q5`) en CUDA, Vulkan y HIP, soporte CUDA para Pascal
  (cc 6.1), y arreglos de contabilidad de VRAM y del servidor. No dice nada de prefill en Vulkan ni de RDNA1. — [Release v1.8.6](https://github.com/RustingStudio/RustingStrata/releases/tag/v1.8.6)
- v1.8.5: Vulkan vuelve a soportar el KV TurboQuant y verifica borradores top-k en la GPU, y HIP encuentra más versiones de
  ROCm. — [Release v1.8.5](https://github.com/RustingStudio/RustingStrata/releases/tag/v1.8.5)
- PR #522 (abierta, 2026-12-19): optimiza los kernels GEMV y de decuantización de Vulkan y fija valores por defecto para RDNA2.
  Desactiva la matriz cooperativa emulada por software en RDNA2 discreta. No es para RDNA1. — [PR #522](https://github.com/RustingStudio/RustingStrata/pull/522)
- PR #496 (abierta): shaders de respaldo `NO_FP16` para GPUs sin `shaderFloat16` (Polaris, Pascal). — [PR #496](https://github.com/RustingStudio/RustingStrata/pull/496)
- Issue #280 (abierta): el prefill en Vulkan es unas 2 veces más lento que en llama.cpp (iGPU 890M: unos 330 frente a 730-810 tok/s).
  El mantenedor pide perfiles (`STRATA_VK_PROF=1`). Otro usuario dice haber subido el prefill de unos 300 a más de 1000 tok/s en
  RDNA2 con optimizaciones propias, y recomienda HIP. — [Issue #280](https://github.com/RustingStudio/RustingStrata/issues/280)
- Issue #436 (abierta): prefill bajo en Vega64 (gfx900, sin matrices cooperativas). — [Issue #436](https://github.com/RustingStudio/RustingStrata/issues/436)
- **Issue #438** (abierta, versiones 1.8.2 y 1.8.4): "Qwen4-35B-A3B loops and mixes languages in Spanish on Vulkan, while
  llama.cpp works cleanly with the exact same GGUF". Se reprodujo en una Vega 64 con GSQ-RCO IQ3_XXS y la tabla n-gram Q8_0. — [Issue #438](https://github.com/RustingStudio/RustingStrata/issues/438)

### Inferences
- Actualizar a la v1.8.6 no debería cambiar el prefill de unos 38-39 tok/s en la RX 5700 XT.
- La issue #438 es relevante para el uso en español de "qwen4-rapido". Conviene comprobar si el usuario ve ese fallo.

### Gaps
- No se leyeron los comentarios de la #438 para ver si tiene solución o un truco para evitarla.
- No hay informes de RustingStrata con `--backend hip` en gfx1010.

## 4. Informes de la familia Strata en AMD RX 5000/6000 y sus velocidades

### Takeaway
En RX 5700 XT, la comunidad reporta con Qwen4-35B-A3B unos **41-53 tok/s de decodificación y 450-550 tok/s de prefill** en
Strata y PolyStrata por HIP. Eso es unas 2 veces la decodificación de RustingStrata en este PC y más de 10 veces su prefill.
Algunas de esas máquinas son muy parecidas a la del usuario (Ryzen 5 3600 con 32 GB). Son cifras de terceros, sin verificar aquí.

### Cited Findings
- **Strata, RX 5700 XT**, Ryzen 5 3600, 31.3 GiB de RAM, Manjaro, ROCm 10.2.0, Strata 0.1.66 ("release build"), Qwen4-35B-A3B
  UD-IQ4_XS, contexto 65536:
  - Chat corto: 50.6 tok/s de decodificación.
  - Prompt de 4K: 523 tok/s; de 16K: 512-536; de 32K: 548.
  - Sesión de agente: 53 tok/s.
  - 9 de 9 "agujas" encontradas hasta 32K; 10 de 12 pruebas de cordura.
  — [Strata PR #9723](https://github.com/Niko1221/Strata/pull/9723)
- **Strata, RX 5700 XT**, i7-11700K, 123 GiB de RAM, Ubuntu 26.04, compilado desde el código (0.1.75, `q4-lite`), Qwen4 Compact
  `.strata`, `--kv q4_0`:
  - Decodificación de unos 41.5 a 43 tok/s y prefill de 176-180 tok/s, de 8K a 64K. Unos 5 060 expertos en VRAM.
  - Con Ultra: unos 12 tok/s.
  - Un cuelgue a 64K se reportó aparte.
  — [Strata #8250](https://github.com/Niko1221/Strata/issues/8250)
- **Strata, RX 5700 XT**, modelo "Coder IQ1_M", 32K: prompt de 115 a 149 tok/s y decodificación de 18 a 23.3 tok/s. Es un modelo
  distinto de Qwen4. — [OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md)
- **Strata, RX 5500 XT** 8 GB, IQ3_S: 15.3 tok/s. — [OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md)
- **PolyStrata, RX 5700 XT**, Windows 11, ROCm 7.x, Ryzen 5 3600X con 32 GB, Qwen4 UD-IQ4_XS, contexto de 262K, con borrador:
  - Contexto de 6K: 41.6 tok/s de decodificación y 534 tok/s de prompt.
  - Contexto de 160K: 27.9 tok/s de decodificación.
  - Prompt de 6 000 tokens con `--stage-next 1`: 552 tok/s.
  — [PolyStrata qwen4.md](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/models/qwen4.md)
- **PolyStrata, RX 6600** 8 GB (gfx1032), Ryzen 5 5600 con 16 GB, Windows, HIP RDNA2, Qwen4 GSQ-RCO IQ3_XXS con MTP: entre 17 y
  26 tok/s. — [PolyStrata #583](https://github.com/simplexai-labs/PolyStrata/issues/583)
- **Port Vulkan de Strata, RX 6900 XT**, Qwen4 UD-Q4_K_XL:
  - Decodificación: 58.8 tok/s sin borrador, 86.4 con MTP y unos 101 con DFlash2. HIP: 47-71 tok/s.
  — [Strata #9123](https://github.com/Niko1221/Strata/issues/9123)
- **RustingStrata en otras AMD**: Vega APU con Qwen4 GSQ-RCO IQ3_XXS, de 10 a 11.5 tok/s; iGPU 890M con unos 30 tok/s de
  decodificación y unos 330 de prefill. — [#250](https://github.com/RustingStudio/RustingStrata/issues/250); [#280](https://github.com/RustingStudio/RustingStrata/issues/280)
- Para comparar (dato del REGISTRO, no de la web): en este PC, RustingStrata 1.8.5 en Vulkan da 22-23 tok/s de decodificación y
  38-39 de prefill; llama.cpp en Vulkan, unos 15 y unos 100.

### Inferences
- Si HIP arranca en esta RX 5700 XT, Strata o PolyStrata podrían duplicar la decodificación (unos 40-50 tok/s) y multiplicar el
  prefill por más de 10 frente a RustingStrata. Leer un documento de 22K tokens pasaría de 9.5 minutos a menos de 1 minuto.
  Son cifras ajenas, con UD-IQ4_XS y otra CPU/RAM. Hay que medir antes de decidir.
- Todos los casos buenos usan HIP. No hay ningún motor de la familia que vaya bien en RDNA1 solo con Vulkan.

### Gaps
- No se sabe cómo instaló exactamente ROCm 10.2.0 en Manjaro el autor de la #9723, ni si "release build" significa un binario
  oficial o compilado por él. Strata no publica paquetes para RDNA1.
- No hay mediciones de consumo de VRAM con la ventana llena en estos informes que permitan comprobar la regla de unos 7.4 GB.
- No se encontraron informes de Project Maya en RX 5000/6000 de 8 GB.
