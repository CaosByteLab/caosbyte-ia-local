# IA local en una RX 5700 XT — pruebas reales (CaosByte)

![La misma RX 5700 XT: 3 tokens por segundo con Ollama en Windows, 13 con llama.cpp y 29 con PolyStrata en Linux](img/de-3-a-29.svg)

<!-- VIDEO: al publicarlo, poner aquí la miniatura con el enlace -->
Todas las mediciones, exámenes y configuraciones de un mes probando modelos de IA **en casa**, en una gráfica
de 2019 de 8 GB que oficialmente no soporta ROCm. Es el material del primer video largo del canal **CaosByte**.

¿De dónde sale cada número del video? **[Del video al dato](docs/09-del-video-al-dato.md)**.

**El PC:** i5-9400 (6 núcleos) · **RX 5700 XT 8 GB** (RDNA1, gfx1010) · 32 GB DDR4-2666 · CachyOS (Linux).

## Pruébalo en tu PC

Para **Linux de 64 bits** con una gráfica que tenga Vulkan (AMD o NVIDIA):

```bash
git clone https://github.com/CaosByteLab/caosbyte-ia-local.git
cd caosbyte-ia-local
./instalar.sh --simular   # mira tu PC y te enseña el plan, sin descargar nada
./instalar.sh             # pregunta antes de seguir
```

Descarga llama.cpp y un modelo que quepa en tu gráfica (entre 3 y 7 GB), comprueba las huellas y hace una primera pregunta. Todo queda en `~/ia-local`, sin
`sudo` y sin tocar nada más: para desinstalar, borra esa carpeta. Está probado en **un solo PC**, el de arriba de la tabla. Instala un modelo pequeño,
no el Qwen4 de 35B del video: ese está en las guías [03](docs/03-moe-en-8-gb.md) y [04](docs/04-polystrata-rocm-rdna1.md).

¿Ya tienes una IA local? Mídela con `./medir.sh` y [comparte cuánto da tu gráfica](COMUNIDAD.md).

> **¿Primera vez aquí?** Empieza por **[docs/00 · Empieza aquí](docs/00-empieza-aqui.md)**: te dice qué leer según lo que
> quieras hacer.

## Guías

| # | Guía | Para qué |
|---|---|---|
| 00 | [Empieza aquí](docs/00-empieza-aqui.md) | El mapa del repositorio y por dónde empezar |
| 01 | [Conceptos](docs/01-conceptos.md) | Tokens, VRAM, cuantización, MoE, Heretic contra Unsloth, LoRA, MTP, Vulkan y ROCm, explicados sin jerga |
| 02 | [Montar llama.cpp](docs/02-montar-llama-cpp.md) | De cero a un servidor local con varios modelos y una interfaz de chat |
| 03 | [Un MoE de 35B en 8 GB](docs/03-moe-en-8-gb.md) | La receta con `n-cpu-moe`, lotes, ventana llena, MTP y LoRA, con los números reales |
| 04 | [PolyStrata por ROCm en RDNA1](docs/04-polystrata-rocm-rdna1.md) | Cómo escribir el doble de rápido en una AMD "sin soporte" |
| 05 | [Examinar un modelo](docs/05-examinar-un-modelo.md) | El examen con el que se eligió cada modelo y cómo repetirlo |
| 06 | [Problemas y soluciones](docs/06-problemas-y-soluciones.md) | Todo lo que falló y cómo se arregló |
| 07 | [Otras gráficas](docs/07-otras-graficas.md) | Qué cambia con otra VRAM, otra marca u otra generación |
| 08 | [Índice de resultados](docs/08-indice-de-resultados.md) | Qué hay en cada carpeta de `resultados/` y qué archivo mirar |
| 09 | [Del video al dato](docs/09-del-video-al-dato.md) | Cada cifra del video, con su minuto, su archivo y cómo repetirla |

## Lo más importante en una tabla

| Modelo | Motor | Escribe | Lee | Contexto | Herramientas | Imágenes |
|---|---|---|---|---|---|---|
| Qwen3.5 9B Heretic | llama.cpp (Vulkan) | ~40 tok/s | ~500 tok/s | 32k | Sí | Sí |
| Nemotron 3.5 Bolt E4B Heretic | llama.cpp (Vulkan) | ~58 tok/s | — | 32k | Sí | Sí |
| Qwen4 35B-A3B Heretic + LoRA | llama.cpp (Vulkan) | ~12-15 tok/s | ~67-83 tok/s | 32k | Sí | No |
| **Qwen4 35B-A3B Heretic** | **PolyStrata (ROCm)** | **~22-29 tok/s** | **~85-94 tok/s** | 32k | Sí | No |

Un modelo de **35 000 millones de parámetros** funciona en una gráfica de 8 GB porque es un *MoE* (mezcla de
expertos): en cada palabra solo trabajan ~3 000 millones. Los expertos más usados se quedan en la VRAM y el resto en la RAM.

## Hallazgos que salen en el video

- **Ollama reiniciaba la GPU** con textos largos. llama.cpp oficial leía ~40 veces más rápido y sin reinicios.
- **PolyStrata por ROCm escribe ~2 veces más rápido** que llama.cpp con el mismo Qwen4, en una gráfica "sin soporte"
  (ROCm viene dentro del programa; no hay que instalarlo en el sistema).
- **Censura:** el modelo oficial (cuantizado por Unsloth) aprobó 2 de 8 peticiones "censurables" en español; la versión
  Heretic, 7-8 de 8. Comprimir un modelo (Unsloth) no es lo mismo que quitarle la censura (Heretic).
- **Medir con el PC libre:** con una videollamada abierta, el mismo modelo bajó de 14.3 a 4.3 tok/s.
- **La VRAM no debe pasar de ~7.4 GB:** si se desborda, la velocidad cae a ~2 tok/s.
- Motores probados y descartados: colibri (~0.2 tok/s en esta GPU), RustingStrata (Vulkan; superado por PolyStrata).

Todo con fechas, números y decisiones en [REGISTRO.md](REGISTRO.md).

## Qué hay en cada carpeta

| Carpeta | Qué hay |
|---|---|
| [docs/](docs/) | Las guías (arriba) |
| [COMUNIDAD.md](COMUNIDAD.md) | Cuánto da cada gráfica, y cómo enviar la tuya |
| [REGISTRO.md](REGISTRO.md) | El historial completo, prueba por prueba |
| [PROCEDIMIENTOS.md](PROCEDIMIENTOS.md) | Recetas: elegir, descargar, examinar, ajustar e integrar un modelo |
| [examenes/](examenes/) | El examen con el que se eligió cada modelo (español, razonamiento, herramientas, visión, el juego de la serpiente…) |
| [resultados/](resultados/) | Los resultados de cada prueba por fecha: JSON, juegos generados en HTML, logs |
| [reports/](reports/) y [research_notes/](research_notes/) | Investigación sobre motores MoE para gráficas RDNA1 |
| [herramientas/](herramientas/) | Descarga con verificación sha256, vigilante de la GPU, comparar versiones de llama.cpp |
| [configuracion/](configuracion/) | La configuración real: coordinador de modelos, servicios systemd, herramientas de Open WebUI, lanzadores de Claude Code |

## Repetir las pruebas

Las instrucciones están en [examenes/LEEME.md](examenes/LEEME.md). Lo que hay en `configuracion/` es la configuración real de este PC, con rutas
abreviadas (`~/…`). Los programas **no entienden la `~`**: la [guía 02](docs/02-montar-llama-cpp.md) trae la orden que pone las tuyas.

> **Cuidado con la GPU:** haz pruebas cortas y revisa `journalctl -k | grep 'ring .* timeout'`. Este PC se colgó una vez.

## Sobre la versión pública

- Las respuestas completas a las peticiones "censurables" se **retiraron**. Quedan las preguntas y las notas.
- Los modelos y los programas de terceros (llama.cpp, PolyStrata, Open WebUI) no están aquí: cada prueba dice qué versión se usó y de dónde salió.

## Licencia

[MIT](LICENSE): puedes usar, cambiar y compartir los scripts, las guías y los datos, citando el aviso de licencia. Los modelos y programas de terceros tienen
cada uno la suya. Las marcas son de sus dueños; este proyecto no está patrocinado.
