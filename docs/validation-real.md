# Validación con claves propias

La suite general usa recursos sintéticos y un transporte reproducible. Ejecuta los siguientes comandos de forma explícita para comprobar tu cuenta y hardware. Comprueba condiciones, créditos, derechos de insumos y tarifas antes de cada generación.

## Credenciales, modelo y precio

Carga `FAL_KEY` en tu entorno local. En PowerShell usa `$env:FAL_KEY` y en Linux el mecanismo de secretos de tu shell. El diagnóstico solo informa presencia. Una consulta de tarifa valida el acceso al API de metadatos sin generar audio o vídeo.

```bash
framecraft doctor
framecraft models
framecraft prices voice-fal --text "Hoy vamos a ver cómo viajan las ondas sísmicas."
framecraft prices flux
framecraft prices kling-motion --seconds 5
```

Si una credencial tiene permisos diferentes en Platforms e Inference, verifica ambos con la siguiente prueba. `voice-eleven` es opcional y usa `ELEVENLABS_API_KEY` y un ID de voz. Revisa su tope de facturación por separado. OpenRouter se configura en tu agente si lo eliges para razonar. Las integraciones fal se basan en [colas](https://fal.ai/docs/api-reference/inference-api/queue/status) y [precios](https://fal.ai/docs/documentation/model-apis/pricing).

## Voz, imagen y vídeo

Los archivos `examples/live-voice.json`, `examples/live-image.json` y `examples/live-video.json` ejercitan voz, voz+imagen y voz+imagen+vídeo respectivamente. Todos duran 12 segundos. Crea el proyecto, copia el plan y reemplaza `RUTA` por la del campo `project` que imprime el CLI.

```bash
framecraft new "Validación de narración es-MX" --name prueba-voz --duration 12
cp examples/live-voice.json RUTA/plan.json
framecraft estimate prueba-voz --cap voice-fal=0.25
framecraft authorize prueba-voz --usd 0.40 --cap voice-fal=0.25
framecraft run prueba-voz
framecraft inspect prueba-voz
framecraft cost prueba-voz
```

Los importes anteriores son topes de ejemplo en USD, independientes de las tarifas actuales. Ajusta los topes a tu presupuesto y a los resultados de `prices`. Como cada plan tiene una escena, la prueba voz genera una solicitud de TTS. Para la prueba de imagen usa `live-image.json` y añade `--cap flux=IMPORTE` a estimate y authorize. Para vídeo, usa `live-video.json` y añade `--cap kling-motion=IMPORTE`. La escena puede solicitar un clip de 10 s; consulta también `prices kling-motion --seconds 10`. El adaptador calcula antes de reservar y bloquea la operación si el importe supera el tope. El presupuesto total debe cubrir todos los recursos iniciales y el margen de reserva si se requiere. Después de inspeccionarlo, el agente escribe una revisión y ejecuta `review`.

| Capacidad | Modelo | Fuente del contrato |
| --- | --- | --- |
| Imagen desde texto | `flux` | [Flux Schnell](https://fal.ai/models/fal-ai/flux/schnell/api) |
| Edición de imagen | `nano-edit` | [Nano Banana Edit](https://fal.ai/models/fal-ai/nano-banana/edit/api) |
| Imagen a vídeo | `kling-motion` | [Kling 2.1 I2V](https://fal.ai/models/fal-ai/kling-video/v2.1/standard/image-to-video/api) |
| Texto a vídeo | `kling-text` | [Kling 2.1 T2V](https://fal.ai/models/fal-ai/kling-video/v2.1/master/text-to-video/api) |
| Voz | `voice-fal`, `voice-eleven` | [ElevenLabs en fal](https://fal.ai/models/fal-ai/elevenlabs/tts/multilingual-v2/api), [API directa](https://elevenlabs.io/docs/api-reference/text-to-speech/convert) |
| Avatar y labios | `omni-avatar`, `sync-lips` | [OmniHuman](https://fal.ai/models/fal-ai/bytedance/omnihuman/v1.5/api), [Sync](https://fal.ai/models/fal-ai/sync-lipsync/v2/api) |
| Música y efectos | `studio-music`, `studio-sfx` | [Stable Audio](https://fal.ai/models/fal-ai/stable-audio-25/text-to-audio/api), [ElevenLabs SFX](https://fal.ai/models/elevenlabs/sound-effects/v3/api) |
| Escalado | `clarity` | [Clarity](https://fal.ai/models/fal-ai/clarity-upscaler/api) |

## GPU, producción y recuperación

```bash
framecraft transcribe voz.wav --device cpu
framecraft transcribe voz.wav --device cuda
framecraft doctor
framecraft status prueba-voz
framecraft resume prueba-voz
framecraft regenerate prueba-voz muestra --voice
```

Los dos primeros comandos son locales y descargan los pesos del modelo si no están en caché. El diagnóstico prueba NVENC codificando un fotograma. La última operación puede generar un nuevo cargo de voz, comprueba autorización de regeneración, vigencia, coste y margen. Regenera sin `--voice` para probar una escena visual como `live-image`.

Para un vídeo entero, pide al agente una idea concreta y deja que complete búsqueda, plan, estimación y revisión. Usa `framecraft policy --usd TOTAL --cap modelo=IMPORTE …` si deseas una autorización compartida, válida para nuevos proyectos normales hasta vencimiento. Es un tope acumulado. `framecraft policy --usd 0` revoca nuevos envíos sobre ese alcance. Cada lote requiere su propia autorización compartida. Ante un acuse perdido, usa los datos del proveedor para conciliar antes de regenerar.

Añade `--live` a `estimate` para consultar tarifas de la lista de operaciones sin ejecutarlas. Los tiempos de vídeo y música se acotan a los máximos del plan para esa consulta. Las unidades y costes vuelven a comprobarse justo antes de reservar un trabajo.
