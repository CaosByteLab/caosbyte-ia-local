# El punto de partida: Ollama en Windows, 3,10 tokens por segundo

El «3» con el que empieza el video sale de esta captura, hecha unos tres meses antes de publicarlo (septiembre u octubre de 2026).
Es anterior al [REGISTRO](../../REGISTRO.md), que empieza el 17 de noviembre.

![Salida de Ollama: 891 tokens en 4 min 47 s, a 3,10 tokens por segundo](captura.png)

| Dato | Valor |
|---|---|
| PC | El mismo: RX 5700 XT de 8 GB, i5-9400, 32 GB de RAM |
| Sistema | Windows 11 |
| Programa | Ollama |
| Modelo | Qwen3.5 9B |
| Escribió | 891 tokens en 4 min 47 s: **3,10 tok/s** |
| Leyó | 18 tokens, a 14,96 tok/s |

## Hasta dónde llega este dato

- Es **una sola respuesta**, no una serie de pruebas. Entonces no se medía con método.
- No se guardaron ni la versión de Ollama ni la cuantización del modelo.
- Recuerdo la memoria de la gráfica llena y el procesador trabajando al máximo, pero de eso no hay captura.
- Con llama.cpp en Linux, otra versión del mismo modelo (la Heretic, en Q5_K_M) escribe a **~40 tok/s**. Entre las dos cifras cambiaron el sistema,
  el programa y el archivo del modelo, así que **no se puede culpar solo a Windows ni solo a Ollama**.

¿Tienes una RX 5700 XT con Windows? [Mide la tuya](../../COMUNIDAD.md): es justo el dato que falta.
