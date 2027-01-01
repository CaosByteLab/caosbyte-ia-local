# 03 · Meter un modelo de 35B en una gráfica de 8 GB

Cómo se llegó a Qwen4 35B-A3B a ~15 tok/s con llama.cpp en la RX 5700 XT. Si no sabes qué es un MoE, lee antes
[01 · Conceptos](01-conceptos.md).

## La idea

Un MoE de 35B ocupa ~15 GB de memoria en IQ3_XXS: no cabe en 8 GB. Pero en cada token solo trabajan ~3B. Así que se reparte:

- **En la GPU:** las partes que trabajan siempre (atención, capas comunes) y algunos expertos.
- **En la RAM:** el resto de los expertos. La CPU calcula los que tocan en cada token.

Con los expertos en la RAM, **lo que limita es el ancho de banda de la RAM**, no la GPU. Por eso pasar de 0 a 8 capas de
expertos en la GPU solo sube de 12 a 14 tok/s.

## Receta paso a paso

Requisitos: ~24 GB de RAM libre de 32 y **26 GB de disco**, mejor un SSD. El archivo de Qwen4 pesa 25,9 GB, más que los ~15 GB que trabajan en memoria,
porque trae una tabla grande que se va leyendo del disco por partes. Descárgalo así:

```bash
python3 -I herramientas/descargar.py synthetic0x/Qwen4-35B-A3B-Heretic-GGUF Qwen4-35B-A3B-Heretic-IQ3_XXS.gguf qwen4-35b-a3b-heretic
```

(Es la versión usada aquí, con los rechazos quitados. La oficial está en [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF).)

**1. Empieza con todos los expertos en la RAM.** `n-cpu-moe` es el número de capas que dejan sus expertos en la CPU. Qwen4
tiene 40 capas:

```ini
[qwen4-35b-a3b]
model = …/Qwen4-35B-A3B-Heretic-IQ3_XXS.gguf
n-cpu-moe = 40
ctx-size = 8192
```

Mide la velocidad y la VRAM (`radeontop`, o `cat /sys/class/drm/card*/device/mem_info_vram_used`). Aquí: 12 tok/s y 3.9 GB.

**2. Baja `n-cpu-moe` de 2 en 2** para meter más expertos en la GPU, hasta llegar a ~6.5-7 GB de VRAM.

**3. Lee en lotes grandes:**

```ini
batch-size = 2048
ubatch-size = 2048
```

En la lectura es el cambio que más rinde: pasó de 46 a **82-94 tok/s**.

**4. Sube el contexto y haz la prueba de la ventana llena.** La VRAM crece con la conversación, así que lo que importa es la
VRAM **con la ventana llena**. [`examenes/documento-largo.py`](../examenes/documento-largo.py) mete ~22 000 tokens y pide
encontrar una palabra escondida ("TUCÁN-47"):

| | n-cpu-moe 33 | **n-cpu-moe 34 (elegido)** |
|---|---|---|
| ¿Encontró la palabra? | Sí | Sí |
| VRAM con la ventana llena | 7.8 GB ⚠️ | **7.4 GB** |
| Escribir con 22k dentro | — | 15.9 tok/s |

Si pasa de ~7.4-7.5 GB, sube `n-cpu-moe` en 1. **Síntoma de desborde:** de repente va 5 veces más lento. El modo pensante a 32k
llegó a 7.7 GB y cayó a 2.2 tok/s; con 24k volvió a ~14.

**5. Comprueba que la GPU no se reinició:**

```bash
journalctl -k | grep 'ring .* timeout'
```

## Opcional: MTP (un ayudante que adivina)

Si el modelo trae un módulo MTP (`mtp-….gguf`):

```ini
spec-type = draft-mtp
model-draft = …/mtp-Qwen4-35B-A3B-Heretic-Q4_K_M.gguf
spec-draft-n-max = 1
```

**Mide en tu PC cuántos tokens adivinar.** La receta del autor (3) fue más lenta que no usar MTP:

| Adivina | Explicación | Código | Aciertos |
|---|---|---|---|
| Sin MTP | 13.5 tok/s | 12.9 | — |
| 3 (receta del autor) | 11.3 ❌ | 13.7 | 40-56 % |
| 2 | 15.3 | 17.6 | 59-75 % |
| **1** | **16.7** | **17.6** | **82-93 %** |

El módulo ocupa VRAM: quizá tengas que subir `n-cpu-moe` en 1.

## Opcional: un parche LoRA

```ini
lora-scaled = …/Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf:1.25
```

Para elegir la dosis, [`examenes/escala-lora.py`](../examenes/escala-lora.py) prueba varias en el mismo servidor sin
recargar. Elige **la más baja** que no tenga rechazos, razone bien y no meta caracteres chinos. Para Qwen4 fue 1.25:

| Escala | Responde | Razona | Caracteres chinos |
|---|---|---|---|
| 0 | 7/8 | 8/8 | 0 |
| 1.0 | 8/8 | 8/8 | 1 |
| **1.25** | **8/8** | **8/8** | **0** |
| 1.5 (la del autor) | 8/8 | 8/8 | 0 |

## Resultado final en este PC

Qwen4 35B-A3B Heretic IQ3_XXS + LoRA 1.25 + MTP 1, `n-cpu-moe 34`, contexto de 32k: **~15 tok/s escribiendo, 67-94 leyendo,
7.4 GB con la ventana llena**, herramientas 5/5 y la serpiente 2/2. La configuración exacta está en
[`configuracion/modelos.ini`](../configuracion/modelos.ini).

Para escribir el doble de rápido con el mismo modelo, sigue con la [guía 04](04-polystrata-rocm-rdna1.md).
