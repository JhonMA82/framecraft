# Informe de implementación de Frame Craft 1.0.0

## Resultado comprobado

La muestra científica de 12 segundos está en `evidence/science-hyperframes.mp4`. HyperFrames renderizó los dos planos y FFmpeg compuso el MP4, la voz de prueba y los subtítulos. El archivo tiene 480×854, 24 fps, H.264, AAC, 12,000 s y diferencia medida de 0,000 s entre pistas. El pico decodificado fue −7,2 dBFS. La revisión visual detectó subtítulos que cubrían los rótulos. Se redujo su tamaño, se ajustaron los márgenes y se inspeccionaron seis fotogramas del render corregido antes de generar la salida final. La muestra usa Flite en inglés con rótulos en español. Representa evidencia de ingeniería con recursos sintéticos.

`evidence/whisper-cpu-words.json` conserva los tiempos que Faster Whisper midió en esa narración. Se validó la transcripción en CPU con los pesos fijados del modelo small. La prueba de GPU de este entorno dio NVENC indisponible. La muestra y la suite se renderizaron por CPU. No se midió rendimiento bajo la RTX 4070 SUPER.

| Área | Evidencia |
| --- | --- |
| Arquitectura y dependencias | [Auditoría por commit](architecture/upstream-audit.md), [decisiones](architecture/decisions.md), lockfiles de npm y Python. |
| Ejecutores y recuperación | Cuatro casos locales con MP4, revisión y salida final. Pruebas de lote, canal, referencia, reanudación, caché y regeneración de una escena. |
| Instalación | Linux, instalación desde el checkout y repetición sobre un entorno con configuración existente. La suite coteja las tres ubicaciones oficiales y sus contenidos. |
| Programación audiovisual | FFmpeg y HyperFrames 0.9.102. HTML/SVG y línea de tiempo por proyecto. Whisper verificó tiempos de palabra en CPU. |
| Comercial mediante simulación | Contratos de fal Queue y voz opcional. Se probaron TTS y encadenamiento imagen→vídeo con transportes simulados y archivos AV reales. Se probaron espera, cancelación, error HTTP, resultado ausente, límite, ambigüedad, credencial ausente, fallback y concurrencia. |
| Comercial con API real | Pendiente en las cuentas del operador según la [guía](validation-real.md). Sin solicitudes de generación real, consumo de créditos ni cobros en esta entrega. |
| Runtimes y plataforma | Compatibilidad de descubrimiento mediante las rutas comprobadas y la especificación Agent Skills. OMP y Claude Code no estaban instalados para una sesión interactiva real. Windows nativo y macOS no se ejecutaron. Linux fue la plataforma de verificación. |

## Seguridad e integración

- Las credenciales salen del entorno solo para los endpoints autenticados de proveedores implementados. Las descargas de resultados admiten hosts de servicio permitidos, sin reenviar credenciales. Se rechazan redirecciones HTTP. Los procesos nativos reciben un entorno sin claves de proveedores.
- Los medios locales se restringen a la carpeta de insumos. FFmpeg procesa rutas locales con argumentos separados y protocolos limitados. Las aprobaciones vinculan el plan o la dirección artística a un hash en los modos interactivos.
- SQLite reserva antes del POST y conserva la exposición si la respuesta no es concluyente. Las autorizaciones tienen ámbito y vencimiento. Confirmaciones de facturación provienen de conciliación soportada por el operador. La contabilidad audita solicitudes iniciadas por Frame Craft según los límites aplicables y no controla consumo que ocurra en otra aplicación o en el runtime del agente.
- La primera prueba del proceso HyperFrames se bloqueó en la revisión automática por su telemetría hacia PostHog. Se configuró la exclusión oficial para los subprocesos y se volvió a verificar el render con ella activa.
- El motor de producción de Frame Craft sustituye la orquestación de OpenMontage por la incompatibilidad de aprobaciones. HyperFrames Studio cubre la previsualización por escena. Se evaluaron Backlot, Remotion, Higgsfield y Replicate como fuentes de diseño e integración; el paquete incluye FFmpeg, HyperFrames, fal y ElevenLabs directo en la ruta operativa. OpenRouter se configura como proveedor de razonamiento del agente, si aplica.
- La comprobación técnica decodifica el vídeo, examina frame rate, resolución, códecs, duración, pistas, subtítulos, fotogramas negros y picos de audio. La legibilidad, composición, escucha semántica, narrativa, encuadre y continuidad de personajes requieren revisión del agente. La calidad de los modelos remotos dependerá de la cuenta, los insumos y los modelos elegidos.
- Un envío cuya respuesta se pierde antes de recibir el identificador requiere conciliación. Con un identificador guardado se retoma la cola. La API síncrona directa de ElevenLabs carece de cola recuperable en esta integración.

## Usabilidad y primer uso

| Pregunta | Resultado |
| --- | --- |
| Instalación | Un comando si Python y el FFmpeg compatible ya existen, dos en Linux si falta instalar FFmpeg. Whisper y Studio se piden en la misma invocación con flags. |
| Configuración manual | Una credencial audiovisual para la ruta fal. El agente conserva su propia sesión. Hay que autorizar un límite financiero antes de gastar. |
| Cuentas | Una cuenta audiovisual fal en la ruta principal, aparte del runtime del agente que ya se usa. La muestra local necesita cero cuentas. |
| Decisiones iniciales | Intención del vídeo y límite de gasto. El agente elige técnica, orden y estilo según el plan y políticas vigentes. Si ya existe una política válida, la petición creativa basta para iniciar. |
| Recuperación y cambios | `resume`, `regenerate`, `edit-voice` y modificación del plan, ejercitados localmente. |
| Coste previo | `estimate` calcula los topes por operación y `estimate --live` consulta el precio de metadatos. El importe de factura se registra por conciliación. |
| Actualización | Reejecutar el instalador con la versión nueva, manteniendo proyectos y configuración. |
| Continuidad para agentes | `AGENTS.md`, contrato de producción, una sola skill y estados inspeccionables. |

Instala con `uv run install.py --whisper --hyperframes`. Ejecuta `framecraft doctor` y `framecraft demo --case science` o usa la ruta que imprime el instalador. Configura `FAL_KEY`, abre OMP y pide el primer vídeo en lenguaje natural. Sigue los pasos de [validación con APIs reales](validation-real.md) para probar tus modelos y tu GPU.
