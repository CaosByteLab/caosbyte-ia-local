# 06 · Problemas que aparecieron (y cómo se resolvieron)

Todos pasaron de verdad en este PC. La fecha remite al [REGISTRO](../REGISTRO.md).

## La GPU y la velocidad

| Síntoma | Causa | Solución |
|---|---|---|
| La pantalla se congela unos segundos; en `journalctl -k` sale `ring … timeout` | La GPU se reinicia porque un trabajo duró demasiado (prompts muy largos, motores nuevos). Pasó con Ollama | Usa el llama.cpp oficial. Haz pruebas cortas y lánzalas con [`vigilante-gpu.sh`](../herramientas/vigilante-gpu.sh), que se detiene al primer reinicio |
| De pronto va 5 veces más lento (2.2 tok/s) | **La VRAM se desbordó** (7.7 GB de 8) | Menos contexto o sube `n-cpu-moe` en 1. Mantén la VRAM por debajo de ~7.4 GB **con la ventana llena** (2026-12-09) |
| Va a 4 tok/s en lugar de 14 | Una videollamada en el navegador estaba usando la GPU | Mide siempre con el PC libre (2026-12-09) |
| La VRAM ya está alta antes de cargar nada | El escritorio y el navegador usan ~1.3 GB | Cierra los programas que usan la GPU antes de las conversaciones largas (2026-12-24) |
| PolyStrata escribe a 8 tok/s | Techo de VRAM demasiado bajo (5600 MiB): la CPU calcula demasiados expertos | `--max-vram-mib 6200` (2026-12-19) |

## Respuestas raras

| Síntoma | Causa | Solución |
|---|---|---|
| Respuestas vacías | El modelo gasta todos los tokens "pensando" | Desactiva el razonamiento: `"reasoning_effort": "none"` en PolyStrata, `reasoning = off` en llama.cpp |
| Se cuela un carácter chino ("tabla de cortar专") | Un fallo del **modelo**, no del motor: pasó 1 de 4 veces tanto en llama.cpp como en RustingStrata | Compruébalo con otro motor antes de culpar al programa (2026-12-19) |
| Un modelo bueno responde mal o sin sentido | Le faltaba la **plantilla de chat** | `jinja = true` y un GGUF con la plantilla incluida (2026-11-17) |
| Respuestas vagas | Las instrucciones pedían "breve y directa" | Cambiar a "completa y bien explicada" (2026-11) |
| Explicaciones larguísimas que se cortan | El modelo no sabe cuándo parar | La regla "máximo 5 pasos, una idea por paso, termina el ejercicio": de 900 tokens cortados a 524 completos (2026-12-16) |
| Inventa un dato (habitantes, precios) | Los modelos pequeños rellenan | Un disparador concreto con la frase exacta. Con búsqueda en internet: "si no pudiste comprobarlo, no des cifras de memoria" (2026-12-15, 12-24) |

## Herramientas

| Síntoma | Causa | Solución |
|---|---|---|
| Le pides crear una carpeta y no hace nada (Open WebUI) | Ese modelo **no tenía herramientas asignadas**. En Open WebUI se asignan modelo por modelo | Espacio de trabajo → Modelos → activa las herramientas (2026-12-20) |
| El modelo repite el mismo comando en bucle | Modelos pequeños sin freno | Un detector en el código de la herramienta bloquea el tercer intento igual (2026-12-15) |
| El detector de bucles no hacía nada | Dos variables con el mismo nombre se pisaban en silencio | Probarlo de verdad: los intentos 1 y 2 pasan y el 3 se bloquea |
| `sudo` no pedía la contraseña desde Open WebUI | El servicio arranca antes que el escritorio y no sabe dónde está la pantalla | La ventana de contraseña consulta la pantalla al abrirse ([`askpass-kde`](../configuracion/herramientas-open-webui/bin/askpass-kde)) (2026-12-12) |
| La búsqueda web no devuelve nada | DuckDuckGo responde con un control antirobots (HTTP 202) | Wikipedia (API oficial) + Yahoo con 3 reintentos (2026-12-24) |

## Servicios

| Síntoma | Causa | Solución |
|---|---|---|
| Tras reiniciar el PC, el puerto 8081 queda vacío | **Ciclo de dependencias:** el coordinador esperaba a llama-server, que espera al final del arranque, que esperaba al coordinador | El coordinador ya no espera a nadie. **Prueba siempre los servicios reiniciando**, no solo a mano (2026-12-18) |
| Cualquier página web podía hablar con Open WebUI | Sin `CORS_ALLOW_ORIGIN`, aunque solo escuche en 127.0.0.1 | `CORS_ALLOW_ORIGIN=http://127.0.0.1:8080;http://localhost:8080` (2026-12-24) |

## Claude Code con modelos locales

| Síntoma | Causa | Solución |
|---|---|---|
| Error de plantilla: "Conflicting thinking settings" | Claude Code envía un nivel de esfuerzo que la plantilla de Qwen4 rechaza | `CLAUDE_CODE_EFFORT_LEVEL=auto` ([`claude-local.sh`](../configuracion/claude-local.sh)) |
| La primera respuesta tarda ~4 min | Las instrucciones de Claude Code son muy largas y el modelo local lee a ~90 tok/s | Normal la primera vez. Para lo pesado, un modelo en la nube |

## Comandos para diagnosticar

```bash
systemctl --user status llama-server ia-coordinador open-webui   # ¿están activos?
ss -ltn | grep -E ':80(80|81|83|85)'                            # ¿quién escucha en cada puerto?
journalctl --user -u llama-server -n 30                          # sus mensajes
journalctl -k --since today | grep 'ring .* timeout'             # ¿reinicios de GPU hoy?
```
