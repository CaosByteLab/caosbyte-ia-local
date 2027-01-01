# 02 · Montar llama.cpp en Linux (lo que se usó en este PC)

Objetivo: un servidor local, en tu propio PC, que sirve varios modelos (uno a la vez) por una API compatible con OpenAI, y
una interfaz de chat encima. En este PC: llama.cpp **b13099** con **Vulkan**, en CachyOS (Arch).

> **¿Con prisa?** [`./instalar.sh`](../instalar.sh) hace los pasos 2, 3, 4 y 6 con un modelo pequeño, en una sola carpeta. Esta guía explica lo mismo paso a
> paso y añade los servicios.

> **Por qué no Ollama:** el Ollama de los repositorios leía a 6-14 tok/s y **reiniciaba la GPU** con prompts de más de ~1 000
> tokens. El llama.cpp oficial leía a ~500 tok/s sin reinicios (ver el [REGISTRO](../REGISTRO.md), 2026-11-17).

## 1. Drivers de Vulkan

En Arch/CachyOS, el driver de AMD para Vulkan es **RADV**, que viene en Mesa (paquete `vulkan-radeon`). Comprueba que ve tu
gráfica:

```bash
vulkaninfo --summary | grep -i devicename
```

Aquí se usó Mesa 26.3.2.

## 2. Descargar llama.cpp (versión Vulkan)

Las versiones están en <https://github.com/ggml-org/llama.cpp/releases>, con nombres como `b13099`. Descarga el paquete
`llama-bXXXXX-bin-ubuntu-vulkan-x64.tar.gz` y **compara su sha256** con el `digest` que muestra GitHub junto al archivo.

Ponlo en su propia carpeta y usa un enlace `actual`, para poder cambiar de versión o volver atrás en un segundo:

```bash
mkdir -p ~/.local/llama.cpp/b13099
tar xzf llama-b13099-bin-ubuntu-vulkan-x64.tar.gz -C ~/.local/llama.cpp/b13099 --strip-components=1
ln -sfn b13099 ~/.local/llama.cpp/actual
~/.local/llama.cpp/actual/llama-server --version
```

[`herramientas/comparar-llamacpp.sh`](../herramientas/comparar-llamacpp.sh) hace esto con una versión nueva y la compara
con la actual antes de cambiar.

## 3. Descargar un modelo

Los modelos GGUF están en Hugging Face. Ponlos en un disco con espacio, porque los grandes pesan 15-32 GB.
[`herramientas/descargar.py`](../herramientas/descargar.py) descarga, continúa si se corta y **verifica el sha256**:

```bash
python3 -I herramientas/descargar.py unsloth/Qwen3.5-9B-GGUF Qwen3.5-9B-Q5_K_M.gguf qwen3.5-9b
```

Lo guarda en `~/.local/share/llama-models/qwen3.5-9b/`. Si tus modelos van en otro disco, pon `MODELOS_DIR=/ruta/a/tu/disco` delante de la orden; mejor una ruta
sin espacios. Los archivos exactos que se usaron en el video están en la [guía 09](09-del-video-al-dato.md#los-archivos-exactos-de-los-modelos).

**Por dónde empezar:** un modelo de 8-9B en **Q5_K_M** (5-7 GB) cabe entero en 8 GB de VRAM y va a ~40-58 tok/s.

## 4. Configurar los modelos (`modelos.ini`)

llama-server en **modo router** lee un archivo con un bloque por modelo, carga el que le pides y descarga el anterior (~5 s).
Las claves son las opciones de `llama-server` sin los guiones. Ejemplo mínimo (el completo está en
[`configuracion/modelos.ini`](../configuracion/modelos.ini)):

```ini
[*]
n-gpu-layers = 99        ; todo lo que quepa, a la GPU
flash-attn = on
cache-type-k = q8_0      ; la caché del contexto, comprimida: ocupa la mitad
cache-type-v = q8_0
parallel = 1
jinja = true             ; usa la plantilla de chat del propio modelo
reasoning = off

[qwen3.5-9b]
model = /home/TU_USUARIO/.local/share/llama-models/qwen3.5-9b/Qwen3.5-9B-Q5_K_M.gguf
ctx-size = 32768
temp = 0.7
top-p = 0.8
top-k = 20
```

**La ruta de `model =` va completa.** La `~` la entiende la terminal, pero llama-server no: busca una carpeta llamada «~» y dice `failed to load`. Si quieres
partir de la configuración completa de este repositorio, esta orden cambia cada `~/` por tu carpeta. No la ejecutes si ya tienes un `modelos.ini`, porque lo
reemplaza:

```bash
sed "s#~/#$HOME/#g" configuracion/modelos.ini > ~/.local/share/llama-models/modelos.ini
```
 Los valores de `temp`, `top-p` y `top-k` son los que recomienda
cada fabricante en la ficha del modelo.

## 5. Arrancarlo como servicio

Un servicio de usuario de systemd lo arranca con el PC y lo reinicia si se cae
([`configuracion/servicios/llama-server.service`](../configuracion/servicios/llama-server.service)):

```ini
[Unit]
Description=llama.cpp (Vulkan) - router de modelos locales
After=default.target

[Service]
ExecStart=%h/.local/llama.cpp/actual/llama-server \
  --models-preset %h/.local/share/llama-models/modelos.ini \
  --models-max 1 --host 127.0.0.1 --port 8085 --no-webui
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

```bash
cp llama-server.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now llama-server
```

`--host 127.0.0.1` significa que solo tu PC puede usarlo. `--models-max 1` evita tener dos modelos en la VRAM a la vez.

> **Pruébalo reiniciando el PC.** Un servicio que arranca bien a mano puede fallar al encender: aquí pasó por un ciclo de
> dependencias (`After=` cruzados). Ver la [guía 06](06-problemas-y-soluciones.md).

## 6. Comprobar que responde

```bash
curl -s 127.0.0.1:8085/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.5-9b","messages":[{"role":"user","content":"Hola, ¿qué eres?"}]}'
```

## 7. Una interfaz de chat

Cualquier programa que hable con la "API de OpenAI" sirve. Pon como dirección `http://127.0.0.1:8085/v1` y cualquier texto
como clave. Aquí se usaron:

- **Open WebUI** (chat en el navegador, con herramientas): [`configuracion/servicios/open-webui.service`](../configuracion/servicios/open-webui.service).
  Las herramientas propias ("Mi PC", "Terminal", "Internet") están en
  [`configuracion/herramientas-open-webui/`](../configuracion/herramientas-open-webui/).
  - **Ojo:** en Open WebUI las herramientas se activan **modelo por modelo**. Un modelo nuevo empieza sin ninguna.
- **Continue** (VS Code), **Page Assist** (navegador) y Claude Code apuntando al servidor local
  ([`configuracion/claude-local.sh`](../configuracion/claude-local.sh)).

## 8. Opcional: el coordinador (dos motores, una entrada)

Cuando se añadió un segundo motor (PolyStrata, [guía 04](04-polystrata-rocm-rdna1.md)), hizo falta que los clientes siguieran
usando una sola dirección. [`configuracion/ia-coordinador.py`](../configuracion/ia-coordinador.py) escucha en el **8081**:

- si pides `qwen4-rapido`, descarga llama-server y enciende PolyStrata;
- con cualquier otro modelo, apaga PolyStrata y usa llama-server.

Así **nunca hay dos motores en la VRAM a la vez**. Si solo usas llama.cpp, no lo necesitas.
