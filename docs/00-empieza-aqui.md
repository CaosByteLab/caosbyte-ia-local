# Empieza aquí

Este repositorio es el cuaderno de laboratorio de un mes probando IA local en un PC normal: una **RX 5700 XT de 8 GB**
(2019), un i5-9400 y 32 GB de RAM, con Linux. Todo lo que dice está **medido en ese PC**. Cuando un dato viene de otra
persona, se indica.

## Elige tu camino

| Si quieres… | Lee esto, en orden |
|---|---|
| **Entender de qué va** (vienes del video) | [01 · Conceptos](01-conceptos.md) → la tabla del [README](../README.md) → [08 · Índice de resultados](08-indice-de-resultados.md) |
| **Probar una IA en tu PC cuanto antes** | [`./instalar.sh`](../instalar.sh): un modelo pequeño, en una sola carpeta. Después, [01 · Conceptos](01-conceptos.md) |
| **Comprobar un número del video** | [09 · Del video al dato](09-del-video-al-dato.md) |
| **Montar lo mismo en tu PC** | [01 · Conceptos](01-conceptos.md) → [02 · Montar llama.cpp](02-montar-llama-cpp.md) → [03 · Un MoE en 8 GB](03-moe-en-8-gb.md) → [06 · Problemas](06-problemas-y-soluciones.md) |
| **Exprimir una AMD antigua (RDNA1)** | [03 · Un MoE en 8 GB](03-moe-en-8-gb.md) → [04 · PolyStrata por ROCm](04-polystrata-rocm-rdna1.md) |
| **Comparar modelos tú mismo** | [05 · Examinar un modelo](05-examinar-un-modelo.md) → [`examenes/`](../examenes/) |
| **Tienes otra gráfica** | [07 · Otras gráficas](07-otras-graficas.md) → [cuánto da cada una](../COMUNIDAD.md) |
| **Ver los datos crudos** | [08 · Índice de resultados](08-indice-de-resultados.md) → [REGISTRO.md](../REGISTRO.md) |

## Cómo leer este repositorio

- **[REGISTRO.md](../REGISTRO.md)** va por fechas: qué se probó, qué números salieron y qué se decidió. Incluye los errores,
  porque cuentan más que los aciertos.
- **[PROCEDIMIENTOS.md](../PROCEDIMIENTOS.md)** son las recetas tal como se usaron en este PC. Las guías de `docs/` explican lo mismo
  con más contexto, pensando en alguien que empieza.
- **`resultados/AAAA-MM-DD-…/`** guarda los archivos de cada prueba: JSON con las respuestas, los juegos HTML que escribieron
  los modelos y logs de la VRAM.
- **`configuracion/`** es la configuración real que funciona hoy. Las rutas son de este PC (`~/.local/…` y un disco de datos en
  `/mnt/nuevovol/IA Local/`): cámbialas por las tuyas, completas y sin `~` ([cómo](02-montar-llama-cpp.md#4-configurar-los-modelos-modelosini)).

## Tres reglas que se aprendieron por las malas

1. **Mide con el PC libre.** Con una videollamada abierta, el mismo modelo bajó de 14.3 a 4.3 tok/s.
2. **No llenes la VRAM.** Si pasa de ~7.4 GB (en una tarjeta de 8), la velocidad se hunde a ~2 tok/s.
3. **Un número calculado no es una medición.** Un motor "debía" ir rápido según las cuentas y en la práctica dio 0.2 tok/s.
   La receta de MTP de otro PC fue más lenta que no usar MTP.
