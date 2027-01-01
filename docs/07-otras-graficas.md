# 07 · Si tienes otra gráfica

Todo lo medido aquí es de **una** RX 5700 XT de 8 GB. Esta página dice qué se puede trasladar a otro PC y qué no.
**Lo que no se ha medido aquí se indica como tal.** Los resultados de otras personas se juntan en [COMUNIDAD.md](../COMUNIDAD.md): manda el tuyo.

## Lo que vale para cualquier PC

- **El método:** medir con el PC libre, un cambio cada vez, repetir la primera medición y vigilar la VRAM con la ventana llena.
- **Denso contra MoE:** un denso tiene que caber en la VRAM; un MoE puede repartirse entre VRAM y RAM.
- **Con los expertos en la RAM, la RAM manda.** Una RAM más rápida (DDR5, doble canal) ayuda más que una GPU mejor.
- **Los números de otros no valen para tu PC.** La receta de MTP del autor fue más lenta aquí. Mide los tuyos.

## Según tu memoria de vídeo

| VRAM | Qué esperar (orientativo, sin medir aquí) |
|---|---|
| 4-6 GB | Densos de 4B en Q5 (~4.5-5 GB en este PC, con el contexto). MoE grandes con casi todos los expertos en la RAM y `n-cpu-moe` alto |
| **8 GB** | **Lo de este repositorio:** densos de 9B en Q5 enteros en la GPU, Qwen4 35B-A3B con `n-cpu-moe` ~34 |
| 12-16 GB | Más expertos en la GPU (`n-cpu-moe` más bajo) o cuantizaciones mejores (IQ4/Q4) |
| 24 GB o más | Un MoE de 35B casi entero en la GPU |

Para ajustar, sigue la receta de la [guía 03](03-moe-en-8-gb.md) desde el paso 1. Los números cambian; el método no.

## Según la marca y la generación

- **AMD RDNA2/RDNA3 o más nueva (RX 6000/7000/9000):** ROCm la soporta mejor y, con Vulkan, tiene instrucciones que RDNA1 no tiene.
  Probablemente lea mucho más rápido que aquí. Con otra GPU habría que recalibrar RustingStrata; probablemente se volvería la mejor
  opción. **Sin medir aquí.**
- **AMD RDNA1 (RX 5500/5600/5700):** lo de este repositorio. PolyStrata `hip-rdna1` + llama.cpp por Vulkan. No uses
  `HSA_OVERRIDE_GFX_VERSION` ([guía 04](04-polystrata-rocm-rdna1.md)).
- **NVIDIA:** Strata y PolyStrata tienen versión CUDA. Como referencia externa, un video mostró una **GTX 1660 Ti de 6 GB** con
  Strata (CUDA) a **~58 tok/s** escribiendo con Qwen4 35B. Más del doble que esta RX 5700 XT, con menos VRAM. **Dato de otra
  persona, no verificado aquí.** Lo que muestra es que estos motores aprovechan muy distinto cada generación de gráfica, más allá
  de la VRAM.
