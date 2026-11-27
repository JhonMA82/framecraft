# Operación y recuperación

## Preferencias persistentes

`framecraft config` entrega la configuración efectiva y `--file` combina un JSON con los valores persistidos. Los canales aplican sus valores a proyectos nuevos. Guarda las claves exclusivamente en el entorno. Ejemplo de canal:

```json
{
  "language": "es-MX",
  "region": "MX",
  "voice": "Aria",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "duration": 60,
  "style": "cinematic-documentary",
  "audience": "Estudiantes de secundaria en México",
  "theme": "Historia en menos de un minuto",
  "brand": {"background": "#201811", "accent": "#EFBC82", "text": "#F5EADC"},
  "budget_usd": "3.00",
  "providers": ["fal"],
  "models": {"tts": "voice-fal"},
  "autonomy": "automatic",
  "transcription": "auto",
  "editorial_rules": ["Atribuir fechas y distinguir reconstrucciones"]
}
```

`width`, `height`, `fps` y `duration` gobiernan la salida. `region`, audiencia, tema, paleta y reglas informan al director. El presupuesto del perfil es el valor propuesto para `authorize` si se omite `--usd`, sin autoautorizar. `retry_reserve_pct` bloquea una porción para regeneraciones con cargo. `authorization_hours` define vigencia. `min_quality` exige esa nota para cada dimensión creativa. `providers` restringe los candidatos de un canal. Guarda los archivos, portadas, voces o animaciones autorizados en `inputs/` del proyecto.

`renderer` admite `auto`, `ffmpeg` y `hyperframes`. Auto usa HyperFrames para escenas programáticas o imágenes si está instalado, y FFmpeg para clips. `encoder` admite `auto`, `cpu` y `nvenc`. H.264/AAC es el formato de entrega. `whisper_device` admite `auto`, `cuda`, `cpu`. `whisper_model` permite un ID conocido por Faster Whisper o un directorio local de pesos. `transcription=whisper` exige tiempos por palabra; `scene` usa ventanas reales de narración con subdivisiones de texto y `auto` intenta Whisper si está disponible. Al automatizar, las evaluaciones creativas quedan a cargo del agente anfitrión.

## Referencias y proyectos

Analiza un archivo local con `reference VIDEO PERFIL`. El director inspecciona la hoja de contactos y registra composición, cámara, tipografía, ritmo, sonido y estructura en `creative`. Usa `new "Intención" --reference PERFIL` para reusar su paleta. Las decisiones de cámara y montaje quedan en el plan nuevo. La detección de cortes estima cambios de escena por umbral y puede omitir disolvencias.

Para corregir subtítulos, edita `scenes[].captions` en `plan.json`, con tiempos relativos a cada escena, y ejecuta `run ID`. Para corregir solo montaje o arte programático, edita el plan y ejecuta `run ID`; el hash conserva los insumos compatibles. Conserva el proyecto y su directorio `.billing` contiguo cuando hagas una copia de seguridad. Un MP4 anterior se conserva como `previous-final.mp4` al iniciar una nueva revisión.

En el resultado editable, `timeline.json` registra los tiempos y media por escena. Los directorios dentro de `editable-project` contienen HTML, SVG, imágenes y render por escena. Puedes inspeccionar o adaptar el HTML en Studio. Para recompilar una personalización en el harness, conserva los cambios en un insumo autorizado y selecciónalo como técnica `external`; `run` reconstruye archivos generados a partir del plan. Guarda por separado las personalizaciones de Studio.

## Estados y errores

| Estado o error | Acción |
| --- | --- |
| `planning` | Proporciona el plan o reanuda a partir de la intención. |
| `blocked`, pago sin acuse | Consulta `cost ID`. Si el proveedor confirma que el trabajo fue rechazado sin cargo, registra `reconcile ID JOB --rejected`. Regenera solo con autorización vigente. |
| Cola con identificador | `resume ID` reanuda el polling. `cancel ID JOB` solicita cancelación; la reserva permanece hasta confirmación del operador. |
| `awaiting-review` | Abre el candidato y fotogramas, corrige lo necesario y registra la revisión. |
| `changes-required` | Corrige únicamente las escenas o pistas afectadas. |
| `complete` | Entrega `final.mp4` y el reporte. |
| Precio ausente, unidad desconocida o clave inválida | Revisa las tarifas y la guía de validación. |
| Whisper falla en CUDA | Prueba `transcribe ARCHIVO --device cpu`. En auto se intenta CPU ante fallo en el worker. CUDA requiere ambiente de CTranslate2, CUDA 12 y cuDNN 9 para la versión fijada. |
| Chromium falla | Ejecuta de nuevo el instalador con `--hyperframes`, comprueba el diagnóstico o cambia el perfil a `ffmpeg` antes de crear el proyecto. |
| La narración dura demasiado o demasiado poco | Ajusta el texto a la duración objetivo. El estado indica la duración medida. |
| Conflicto de archivo al instalar | Usa un workspace distinto con `--project-local` o resuelve el conflicto en la ruta indicada por el instalador. |

Un coste aparece confirmado solo al conciliar con el importe real. Usa `reconcile ID JOB --confirmed IMPORTE_USD` con evidencia del proveedor. `cost` usa microdólares y muestra la suma histórica estimada, reservas activas y máximos retenidos como desconocidos. Un límite nuevo se evalúa contra todos los compromisos de ese alcance.
