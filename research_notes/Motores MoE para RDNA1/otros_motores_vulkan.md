# Otros motores (no Strata, no llama.cpp principal) para MoE con descarga parcial en RX 5700 XT (Vulkan, RDNA1)

Fecha de la investigación: 2026-12-19. Solo lectura web; no se descargó ni ejecutó nada.
Hardware objetivo: RX 5700 XT 8 GB (gfx1010, solo Vulkan), i5-9400 (AVX2, sin AVX-512), 32 GB DDR4-2666.
Modelo objetivo: Qwen4-35B-A3B (256 expertos/capa, 40 capas, 8 activos), 32k, VRAM < ~7.4 GB.
Línea base: llama.cpp b13099 Vulkan n-cpu-moe 34 = ~15 tok/s decode, ~100 prefill; RustingStrata = 22-23 decode, 38 prefill.

## Pregunta 1: ¿Cuáles funcionan hoy con Vulkan en una tarjeta RDNA1 y cuáles son solo CUDA/ROCm? (inventario)

### Takeaway
Casi todo el ecosistema de "MoE con expertos en CPU/caché de expertos" es solo CUDA (o ROCm). Para Vulkan en AMD hay muy pocas opciones reales: **colibri** (motor en C, Vulkan, soporta Qwen4-35B-A3B desde v2.4.0, 6 dic 2026, con capa de expertos "calientes" en VRAM y MTP) es el único motor independiente encontrado que encaja de verdad. El resto son forks/parches de llama.cpp (koboldcpp, caché MoE de llama.cpp, vulkan-moe-streaming) o motores sin Vulkan útil (ik_llama.cpp, KTransformers, PowerInfer, fastllm, mistral.rs, MLC-LLM sin pruebas MoE en Vulkan, motores de investigación en PyTorch/CUDA).

### Cited Findings

**colibri (JustVugg) — candidato principal**
- Motor de inferencia en C, Apache-2.0, para MoE grandes: mantiene la parte activa en memoria rápida y transmite el resto desde disco — [colibri README](https://github.com/JustVugg/colibri)
- Backends: CPU, **Vulkan (cualquier GPU con driver Vulkan 1.2: AMD, Intel, NVIDIA)**, CUDA, Metal — [colibri README](https://github.com/JustVugg/colibri)
- Funciones MoE: expertos calientes en GPU, tibios en RAM, fríos desde NVMe; caché LRU por capa + conjunto "hot" fijado que aprende de tu uso; prefetch; decodificación especulativa con cabezas MTP y prompt lookup — [colibri README](https://github.com/JustVugg/colibri)
- Modelos: Qwen3.6-35B-A3B, Qwen3-Coder-30B-A3B, Qwen3.8-Flash-Next, **Qwen4-35B-A3B**, GLM-5.2, Kimi K3, DeepSeek V4, etc. — [colibri README](https://github.com/JustVugg/colibri)
- Versiones: v2.0.0 (6 oct) "Vulkan en todos los motores"; v2.1.0 (31 oct) soporte GGUF en todos los motores; v2.2.0 (22 nov); v2.3.0 (3 dic); **v2.4.0 (6 dic 2026, la última): soporte Qwen4-35B-A3B** y arreglos del plan de KV en tarjetas pequeñas — [colibri releases](https://github.com/JustVugg/colibri/releases)
- Binarios publicados con `SHA256SUMS.txt`; los de v2.1.0 de Linux x86-64 etiquetados para AVX2; v1.12.1 añadió ruta SSE4.1 y ruta AVX-512/AMX opcional para algunos kernels int4 (no es requisito) — [colibri releases](https://github.com/JustVugg/colibri/releases)
- Números Qwen4-35B-A3B UD-Q4_K_XL: 78–106 tok/s CUDA, **61–65 tok/s Vulkan**, 9.6–13 CPU — [colibri README](https://github.com/JustVugg/colibri). OJO: el 61–65 Vulkan se midió en una **NVIDIA RTX PRO 4000 Blackwell 24 GB** + i5-13500 + 62 GB RAM, no en AMD; con `--vram 8` (límite de 8 GB) dio 29–39 tok/s con 131072 posiciones en esa misma tarjeta — [colibri releases](https://github.com/JustVugg/colibri/releases)
- Pruebas en AMD reportadas: Radeon 780M (Qwen3.6-35B-A3B 9.9 tok/s Vulkan), Radeon 8060S (Qwen3.6-35B-A3B 53.5 tok/s), RX 9060 XT, RX 7600M XT (`--vram 5`); "FP4 expert group 37-39% más rápido en RDNA3" — [colibri README](https://github.com/JustVugg/colibri), [colibri releases](https://github.com/JustVugg/colibri/releases)
- La variante IQ3_XXS de Qwen4-35B-A3B figura con 14 GB de pesos — [colibri releases](https://github.com/JustVugg/colibri/releases)

**ik_llama.cpp**
- README actual: backends **CPU y CUDA** solamente; novedades MoE recientes: caché dinámica de expertos, `--moe-cache-cpu-share`, y (16 nov 2026) decode MoE hasta ~5x en CPU con prompt vacío/sin warmup — [resumen de búsqueda del README](https://github.com/ikawrakow/ik_llama.cpp) (dato vía resumen del buscador; no abrí el README completo)
- Historia de Vulkan: jul 2025 ikawrakow dijo que el Vulkan era "usable" y mejor que llama.cpp en un MoE (PR #584), pero mucho más lento que CUDA en la misma GPU; PR #608 portó el Vulkan de mainline. En 2026 hubo un port comunitario (accaldwell, 28 mar) y una rama de 125 commits de sayap (19 ago, con IQK/Trellis y MTP) **no fusionados**; ikawrakow dijo que no tiene tiempo para mantener Vulkan — [Discusión #590](https://github.com/ikawrakow/ik_llama.cpp/discussions/590)
- Reseña de ago 2026: "no hay soporte activo de Metal, ROCm ni Vulkan"; para GPU AMD recomienda llama.cpp principal — [aifoss.dev](https://aifoss.dev/blog/ik-llamacpp-review-cpu-inference-2026/)

**KTransformers (kvcache-ai)**
- AMD solo vía ROCm (desde 15 mar 2025); Intel Arc (may 2025), Ascend (oct 2025); ningún rastro de Vulkan; instalación de kt-kernel lista CUDA SM 80/86/89/90 — [GitHub kt-kernel](https://github.com/kvcache-ai/ktransformers/tree/main/kt-kernel), [KTransformers](https://github.com/kvcache-ai/ktransformers)
- 26 mar 2026 (v0.5.3): backend CPU **solo AVX2** para MoE (BF16, FP8, GPTQ-INT4); también backend "Llamafile" AVX2/AVX512 con pesos GGUF — [Phoronix](https://www.phoronix.com/news/KTransformers-0.5.3)

**PowerInfer / PowerInfer-2 / SmallThinker (SJTU-IPADS → Tiiny-AI)**
- Backends: CUDA, ROCm/HIP (desde 17 may 2024), CPU; Metal "próximamente"; **Vulkan no se menciona** — [PowerInfer README](https://github.com/Tiiny-AI/PowerInfer)
- Solo modelos con activación ReLU/ReGLU/Squared-ReLU y predictores entrenados (Falcon-40B, Llama2 ProSparse, Bamboo-7B…); no sirve para Qwen — [PowerInfer README](https://github.com/Tiiny-AI/PowerInfer)
- PowerInfer-2 solo anunciado (jun 2024, móviles); SmallThinker (jul 2025) es una familia de modelos propios (21BA3B, 4BA0.6B) y su framework vive en `smallthinker/` — [PowerInfer README](https://github.com/Tiiny-AI/PowerInfer), [arXiv SmallThinker](https://arxiv.org/html/2507.20984v2)
- SmallThinker tiene soporte en llama.cpp principal (PR #14898), sin las optimizaciones de PowerInfer — [llama.cpp PR #14898](https://github.com/ggml-org/llama.cpp/pull/14898)

**fastllm (ztxz16)**
- CUDA, ROCm, CPU, NUMA, disco; `--moe_device` (cpu/cuda/numa/disk), `--moe_cuda_cache` para cachear expertos en GPU; guías de Qwen3.5/3.6/3.8; AMD solo vía ROCm; no se encontró Vulkan — [fastllm README_EN](https://github.com/ztxz16/fastllm/blob/master/README_EN.md), [fastllm](https://github.com/ztxz16/fastllm)

**mistral.rs**
- No se encontró backend Vulkan nativo. La descarga de expertos MoE a CPU (estilo `--n-cpu-moe`) fallaba ("moe experts fast decode not implemented") y se arregla en PR #2556; en x86_64 el camino CPU MoE era muy lento (0.3 tok/s → 20.7 tok/s con caché de matmuls por experto, en RTX 4090) — [Issue #2492](https://github.com/EricLBuehler/mistral.rs/issues/2492), [PR #2556](https://github.com/EricLBuehler/mistral.rs/pull/2556), [Issue #2557](https://github.com/EricLBuehler/mistral.rs/issues/2557)
- Un proyecto que lo probó (nov 2026) vio que `indexed_moe_forward` de candle es solo GPU y que la generación en CPU entra en pánico; lo abandonaron por llama.cpp-Vulkan — [GridTalk PR #1](https://github.com/sjvrensburg/GridTalk/pull/1)

**AmaFloat (AmaLS367)** — motor Rust con backend Vulkan propio
- Dice soportar Qwen4 MoE con `--expert-vram`, `--expert-cache`, `--kv-host` y expertos en memoria host-visible; requiere Vulkan 1.2 con buffer device address, scalar block layout, 16-bit storage, shaderInt64 y **subgroup size 32**; el motor Vulkan **"aún no se ha ejecutado en hardware AMD"**; solo benchmarks en RTX 3050 Laptop y modelos pequeños; sin cifras de decode de Qwen4 completo — [AmaFloat](https://github.com/AmaLS367/AmaFloat)

**MLC-LLM / TVM**
- Existe `qwen3_moe` como tipo de modelo, probado solo con `--device cuda` (Jetson Thor, ~72 tok/s, ~3x llama.cpp allí); ninguna prueba de Qwen3-MoE en Vulkan encontrada; Qwen3.5 (Gated DeltaNet + MoE) requiere soporte en TVM; issue público pregunta si el proyecto está abandonado — [NVIDIA forum](https://forums.developer.nvidia.com/t/prefill-speed-on-mlc-significantly-slower-than-llama-cpp-on-jetson-thor-any-optimization-suggestions/343483), [web-llm #778](https://github.com/mlc-ai/web-llm/issues/778), [mlc-llm #3382](https://github.com/mlc-ai/mlc-llm/issues/3382)
- MLC no tiene descarga de expertos a CPU (no encontrado ningún indicio).

**koboldcpp**
- `--moecpu [N]` desde v1.97.4 (ago 2025) = equivalente a n-cpu-moe — [release 1.97.4](https://github.com/LostRuins/koboldcpp/releases/tag/v1.97.4)
- v1.111.x (abr 2026): "si usas AMD, recomendamos probar primero la opción Vulkan del build nocuda"; última versión 1.124.2 (2 nov 2026) — [release 1.111.2](https://github.com/LostRuins/koboldcpp/releases/tag/v1.111.2), [koboldcpp.dev](https://koboldcpp.dev/releases/)
- Bug abierto: `--routermode` + `--moecpu` combinados falla (persistía en 1.124.2) — [Issue #2045](https://github.com/LostRuins/koboldcpp/issues/2045)

**Parches/forks de llama.cpp con caché de expertos**
- **llama.cpp principal ya tiene caché GPU de expertos** (`--moe-cache-mib`, PR #29887, b11480, 7 oct 2026; `--moe-cache-cpu-share` en b12191; `--moe-cache-fit` en b13435, 17 dic 2026) — [PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887), [resumen de búsqueda](https://github.com/ggml-org/llama.cpp/issues/30697)
- En Vulkan da problemas: crash al cargar con 8000 MiB en RX 6900 XT ("exceeds device buffer size limit"; con 2048 carga pero la caché parece inactiva) — [Issue #30697](https://github.com/ggml-org/llama.cpp/issues/30697); "failed to allocate buffer for MoE cache" en Radeon 780M con Qwen3.6-35B-A3B, build 13002, funciona bajando el tamaño — [Issue #33817](https://github.com/ggml-org/llama.cpp/issues/33817)
- El autor reconoció que "las subidas por lotes de Vulkan aún no están optimizadas"; una prueba AMD (R9700) con 94.4% de aciertos fue más lenta (23.2 vs 43.3 tok/s) — [magica.com](https://magica.com/news/llama-cpp-gpu-cache-host-memory-moe-experts)
- En iGPU Intel Arc 140V la caché MoE perdió contra la descarga completa — [DEV](https://dev.to/maruhana/llamacpp-v1-on-an-integrated-gpu-long-prompts-read-about-2x-faster-and-the-moe-cache-lost-to-7af)
- **llama-moe-cache / FATE (ongunm)**: ~500 líneas sobre llama.cpp, **solo CUDA** (stream de prefetch CUDA); Qwen3-30B-A3B en RTX 4070 Ti: 33.74 → 64.45 tok/s, pero prefill 4 vs 56 tok/s — [llama-moe-cache](https://github.com/ongunm/llama-moe-cache)
- **vulkan-moe-streaming (akinauphill)**: parche de llama.cpp b11518 para AMD/Vulkan, transmite expertos desde NVMe con caché en RAM y nivel "hot" en VRAM; probado solo en RX 7800 XT 16 GB con GLM-5.3-Flash 87 GB; **dice explícitamente que no es para modelos que caben en RAM** — [vulkan-moe-streaming](https://github.com/akinauphill/vulkan-moe-streaming)

**Motores de investigación (caché/prefetch de expertos)**
- Código público: MoE-Infinity (TorchMoE/EfficientMoE), AdapMoE (PKU-SEC-Lab), Fiddler (efeslab); HOBBIT sin repo público — [MoE-Infinity arXiv](https://arxiv.org/abs/2401.14361v2), [encuesta verdict-sweep](https://github.com/animaresearch/verdict-sweep/blob/main/examples/moe-offloading-survey.md)
- ProMoE dice integrarse en transformers y llama.cpp, 2.13x prefill / 2.84x decode frente a otros sistemas de offloading — [ProMoE arXiv](https://arxiv.org/html/2410.22134v1)
- Apto (arXiv nov 2026): híbrido CPU-GPU adaptativo, 1.52x decode medio vs "baselines" sin nombre; sin URL de código ni hardware en el resumen — [Apto arXiv](https://arxiv.org/abs/2611.01859)

### Inferences
- Para la RX 5700 XT, la única alternativa nueva con posibilidades reales de superar 15 tok/s (llama.cpp) y quizá 22-23 (RustingStrata) es **colibri**: tiene Vulkan, Qwen4-35B-A3B, VRAM limitada (`--vram N`), expertos calientes en VRAM y MTP. No hay ninguna medición en RDNA1; las cifras publicadas son en tarjetas mucho más rápidas (Blackwell, RDNA3), así que hay que medirlo.
- Riesgo RDNA1 para colibri/AmaFloat: piden Vulkan 1.2 con buffer device address y (AmaFloat) subgroup size 32. RADV en RDNA1 soporta wave32, así que probablemente funcione, pero no lo verifiqué para colibri; AmaFloat ni siquiera se ha probado en AMD.
- Colibri publica binarios con SHA256SUMS; según las reglas del proyecto haría falta autorización explícita del usuario antes de ejecutar uno.
- La caché `--moe-cache-mib` ya está dentro de llama.cpp b13099 (existe desde b11480 y el issue #33817 la usa en b13002), pero en Vulkan/AMD tiene límites de tamaño de buffer y resultados poco convincentes. Con solo ~1-2 GB libres de VRAM tras la base del modelo y 32k de KV, el beneficio probable es pequeño; vale una prueba corta con tamaños ≤ 2 GB.
- ik_llama.cpp, KTransformers, fastllm, PowerInfer, llama-moe-cache y los motores de investigación quedan descartados para la GPU (sin Vulkan útil). ik_llama.cpp solo podría ser útil en modo CPU puro, que sería más lento que el actual.
- LM Studio / Jan: no se investigaron a fondo; son envoltorios de llama.cpp y no hay indicio de funciones MoE propias.

### Gaps
- No encontré ninguna medición de colibri (ni de ningún motor de esta lista) en RDNA1 / RX 5700 XT ni en tarjetas de 8 GB AMD de esa generación.
- No verifiqué el uso de VRAM de colibri con Qwen4 + 32k de contexto en 8 GB, ni si su prefill en Vulkan con `--vram 8` es mejor o peor que llama.cpp.
- No confirmé si las ramas Vulkan comunitarias de ik_llama.cpp (sayap) funcionan en RDNA1.
- MoE-Lightning, Pre-gated MoE, HOBBIT: no confirmé el estado del código; todos los sistemas de investigación encontrados están sobre PyTorch/CUDA (inferido por su base; no verifiqué cada repo).
- Strix/otros proyectos "2025-2026 para AMD/Vulkan" aparte de colibri y vulkan-moe-streaming: no encontré más.

## Pregunta 2: ¿Cuáles tienen optimizaciones de CPU que importen con expertos en DDR4 y una CPU AVX2 de 6 núcleos?

### Takeaway
ik_llama.cpp es el mejor motor CPU conocido (≈2x el decode de llama.cpp en sus propias pruebas, kernels pensados para AVX2), pero no tiene Vulkan, así que no puede combinarse con la RX 5700 XT. KTransformers ahora tiene un backend AVX2, pero su GPU es solo CUDA/ROCm. Colibri tiene ruta AVX2 y aprende un conjunto de expertos calientes para la GPU, que es la forma más directa de reducir el trabajo de la CPU en este PC.

### Cited Findings
- ik_llama.cpp: ~5.05 vs 2.70 tok/s frente a llama.cpp en la misma máquina (Xeon E5-2683 v4; cifra del propio proyecto, discusión #164); el piso x86 es "AVX2 o superior"; prompt processing "sustancialmente más rápido" sin cifras — [aifoss.dev](https://aifoss.dev/blog/ik-llamacpp-review-cpu-inference-2026/)
- ik_llama.cpp nov 2026: decode MoE hasta ~5x en CPU en el caso "prompt vacío / warmup off" (caso concreto, no general) — [resumen de búsqueda del README](https://github.com/ikawrakow/ik_llama.cpp)
- KTransformers v0.5.3: backend AVX2 para MoE (BF16, FP8, GPTQ-INT4); Phoronix señala que AVX-512/AMX rinde mucho mejor — [Phoronix](https://www.phoronix.com/news/KTransformers-0.5.3)
- PowerInfer: x86-64 con AVX2 soportado, pero solo modelos ReLU con predictores — [PowerInfer README](https://github.com/Tiiny-AI/PowerInfer)
- fastllm: optimizado para servidores EPYC multi-NUMA; credita a KTransformers por la planificación dinámica de hilos MoE — [fastllm](https://github.com/ztxz16/fastllm)
- colibri: Qwen4-35B-A3B en CPU pura 9.6–13 tok/s (en i5-13500 + DDR de 62 GB); binarios Linux etiquetados AVX2; ruta SSE4.1 y AVX-512/AMX opcional — [colibri README](https://github.com/JustVugg/colibri), [colibri releases](https://github.com/JustVugg/colibri/releases)
- mistral.rs: camino CPU MoE en x86 muy lento hasta parches recientes — [Issue #2557](https://github.com/EricLBuehler/mistral.rs/issues/2557)

### Inferences
- Con DDR4-2666 de doble canal (~42 GB/s teóricos) el decode de los expertos en CPU está limitado por ancho de banda; los kernels más rápidos (ik_llama.cpp) ayudan sobre todo en prefill, no tanto en decode. Lo que más mueve la aguja es tener más expertos "calientes" en VRAM (lo que hacen colibri y RustingStrata) y MTP.
- Combinar CPU de ik_llama.cpp con GPU Vulkan no es posible hoy sin la rama no fusionada de sayap.

### Gaps
- No hay benchmarks de ik_llama.cpp ni de KTransformers-AVX2 en un i5-9400 o CPU de 6 núcleos AVX2 con Qwen3/Qwen4-MoE.
- No encontré cifras de prefill de colibri en CPU AVX2.

## Pregunta 3: ¿Hay comparaciones publicadas que muestren que son más rápidos que llama.cpp en MoE con descarga a CPU?

### Takeaway
Sí, pero casi todas en CUDA: llama-moe-cache (1.91x), la caché MoE de llama.cpp (hasta 2.2x en RTX 5090), MLC en Jetson (~3x), mistral.rs no. En AMD/Vulkan solo hay vulkan-moe-streaming (1.9x decode, 7x prefill, pero en un caso donde el modelo no cabe en RAM) y las cifras de colibri (sin comparación directa con llama.cpp en la misma máquina). Ninguna en RDNA1.

### Cited Findings
- llama.cpp caché MoE: RTX 5090 30.8 → 67.8 tok/s (89% de aciertos, caché 19 GB); RTX 4090 25.0 → 40.7; T4 Qwen3-30B-A3B 22.6 → 43.2; RTX 3060 +29%; en una RTX 3090 solo 1-5% mejor que un `--n-cpu-moe 44` bien ajustado — [resumen de búsqueda (openclawdc, inferprice, etc.)](https://openclawdc.com/blog/llama-cpp-moe-cache-explained/)
- AMD R9700: con caché 16000 MiB y 94.4% de aciertos fue 23.2 tok/s vs 43.3 con todo residente (no compara contra n-cpu-moe; backend no indicado) — [magica.com](https://magica.com/news/llama-cpp-gpu-cache-host-memory-moe-experts)
- llama-moe-cache (CUDA): 1.91x decode en Qwen3-30B-A3B, pero prefill 14x más lento — [llama-moe-cache](https://github.com/ongunm/llama-moe-cache)
- vulkan-moe-streaming (RX 7800 XT): 2.3 → 4.5 tok/s decode, 11 → 81 tok/s prefill, modelo de 87 GB en 32 GB de RAM — [vulkan-moe-streaming](https://github.com/akinauphill/vulkan-moe-streaming)
- Una guía de la RX 580 dice que en Vulkan la sobrecarga de transferencia CPU↔GPU anula las ganancias de descargar MoE — [ai-local-rx580-stack](https://huggingface.co/aivisionslab/ai-local-rx580-stack)
- Strata (otro equipo lo cubre) aparece en el blog de HF con 82–88 tok/s vs 63–64 de llama.cpp `--fit on`; el blog dice que si los expertos caben en RAM llama.cpp es difícil de superar — [HF blog](https://huggingface.co/blog/moe-expert-streaming)
- MLC-LLM `qwen3_moe` en Jetson Thor (CUDA): ~72 tok/s, ~3x llama.cpp, pero prefill más lento — [NVIDIA forum](https://forums.developer.nvidia.com/t/prefill-speed-on-mlc-significantly-slower-than-llama-cpp-on-jetson-thor-any-optimization-suggestions/343483)

### Inferences
- El patrón repetido es: las cachés de expertos suben el decode pero a menudo empeoran el prefill. RustingStrata ya muestra eso aquí (22-23 decode vs 38 prefill). Cualquier candidato (colibri incluido) debe medirse en ambos.
- Orden sugerido de pruebas (cortas, con el vigilante GPU y sin otro motor en VRAM): 1) colibri v2.4.0 Vulkan con Qwen4-35B-A3B IQ3_XXS/IQ4_XS y `--vram 6`/`7` a 32k (tras autorización y verificación sha256); 2) `--moe-cache-mib` ≤ 2048 en el llama.cpp actual, comprobando que el log muestre la caché activa.

### Gaps
- Ninguna comparación cabeza a cabeza en AMD Vulkan con un modelo que cabe en RAM (el caso de este PC).
- Colibri no publica comparación contra llama.cpp en la misma máquina.
