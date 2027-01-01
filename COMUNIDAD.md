# ¿Cuánto da tu gráfica?

Los números de este repositorio son de **un solo PC**. Aquí se juntan los de otras personas, para que quien tenga tu misma gráfica sepa qué esperar.

## Envía el tuyo

1. Enciende tu IA local con el programa que uses. Si no tienes ninguna, [`./instalar.sh`](instalar.sh) te monta una.
2. Cierra videollamadas y juegos.
3. Ejecuta `./medir.sh`. Tarda entre 1 y 5 minutos y **no envía nada**: te enseña una fila para copiar.
4. Pégala en [este formulario](https://github.com/CaosByteLab/caosbyte-ia-local/issues/new?template=resultado.yml).

La fila lleva tu gráfica, procesador, RAM, sistema y modelo. No lleva tu usuario ni el nombre de tu PC. El formulario sí es público y sale con tu cuenta de GitHub.

También valen los resultados malos: saber qué **no** funciona ahorra tiempo a los demás.

## Resultados

Ordenados por gráfica. Todo en tokens por segundo.

| Gráfica | Procesador y RAM | Sistema | Programa | Modelo y archivo | Explicar | Programar | Leer | Quién |
|---|---|---|---|---|---|---|---|---|
| RX 5700 XT · 8 GB | i5-9400 · 32 GB DDR4 | CachyOS | PolyStrata v0.2.20-poly.16 (ROCm) | Qwen4 35B-A3B Heretic · IQ3_XXS | 29,4 (mejor marca) | 23,1 | 85 | CaosByte |
| RX 5700 XT · 8 GB | i5-9400 · 32 GB DDR4 | CachyOS | PolyStrata v0.2.20-poly.16 (ROCm) | Qwen4 35B-A3B · UD-IQ4_XS | 26,4 | 29,0 | 64 | CaosByte |
| RX 5700 XT · 8 GB | i5-9400 · 32 GB DDR4 | CachyOS | llama.cpp b13099 (Vulkan) | Qwen4 35B-A3B Heretic + LoRA · IQ3_XXS | 12,7 | 12,5 | 83 | CaosByte |
| RX 5700 XT · 8 GB | i5-9400 · 32 GB DDR4 | CachyOS | llama.cpp b13099 (Vulkan), con `instalar.sh` | Qwen3.5 9B · Q4_K_M | 50,4 | 51,3 | 528 | CaosByte |

Las tres primeras filas son la segunda pregunta de explicar del 19-dic, con el motor ya caliente. `medir.sh` hace la **media** de dos, así que puede salir algo más baja.

### Publicados en otros sitios

No se midieron con `medir.sh` ni se han comprobado aquí.

| Gráfica | Programa | Modelo | Escribe | Fuente |
|---|---|---|---|---|
| GTX 1660 Ti · 6 GB | Strata (CUDA) | Qwen4 35B-A3B · IQ4_XS | 58 de media | [Red Stapler](https://www.youtube.com/watch?v=O0GKHdyq9Ho) |
| RTX 3060 · 12 GB | llama.cpp | Qwen4 35B-A3B · IQ4_XS | 68,3 · con ayudante, 108,1 | [sudoingX](https://github.com/sudoingX/qwen4-35b-mtp) |

**No compares filas como si fuera una carrera:** cambian el programa, el archivo del modelo, los ajustes y el resto del PC.
