# Contratos de ejecución

| Responsabilidad | Fuente |
| --- | --- |
| Intención, preferencias, canal y formato | `project-manifest.json` de Frame Craft. |
| Pipeline y skill de etapa | `pipeline_defs` y `skills` de OpenMontage. |
| Progreso, artefactos canónicos e historial | `checkpoint_<etapa>.json`, `artifacts/` e `history/` de OpenMontage. |
| Autorización, reserva, conciliación y acuses comerciales | SQLite de Frame Craft. |
| Medición de referencia | FFmpeg y `hyperframes measure`, con interpretación del agente como entrada explícita. |
| Composición y revisión inicial | `VideoCompose` y `HyperFramesCompose` por su registro nativo. |
| Seguimiento | API y UI de Backlot, con el mismo directorio de proyectos. |

`montage_worker.py` se ejecuta en el entorno Python del checkout fijado. Carga los esquemas originales, resuelve el siguiente paso con `get_next_stage` y avanza con `write_checkpoint`. Los artefactos de etapa se guardan junto a los checkpoints para Backlot. Los documentos y composiciones se mantienen bajo el directorio del proyecto. Usa la interfaz `montage` para producciones nuevas y los comandos anteriores para reanudar proyectos legados. El instalador conserva ambas rutas.

## Delegación y límites

La política contiene presupuesto total en micro-USD, topes por modelo, proveedores, fallback, reserva para regeneración, calidad y vencimiento. Frame Craft vincula la política al pipeline y render elegido. El ejecutor nativo vuelve a leer la política SQLite al comprobar el recibo. La huella cubre todo el alcance, y el recibo está limitado a etapa e ID. El parche de checkpoint añade un campo separado para esta aprobación delegada. No marca consentimiento humano. Backlot muestra «pre-authorized». En asistido se presenta la propuesta o idea inicial. En director se mantienen las compuertas declaradas por upstream. La aprobación de un borrador usa sus artefactos persistidos.

La ejecución comercial se permite en assets mediante el broker. Los adaptadores upstream para FLUX.3 y Kling O3 seleccionan y construyen peticiones con sus esquemas. El broker solicita tarifa, reserva y envía. Las rutas anteriores siguen disponibles a través del mismo broker cuando no existe adaptación nativa. El subproceso de OpenMontage no recibe claves, ni carga un archivo .env. La capacidad del usuario de ejecutar software fuera de Frame Craft queda fuera de este contrato.

Una respuesta incierta al envío retiene el importe y bloquea el reenvío automático. Una respuesta inequívoca puede admitir el siguiente modelo de la misma capacidad y sujeta a la política. Los modelos y el renderer no cambian de manera implícita. Un fallback de renderer requiere volver al montaje bajo una autorización adecuada. La invalidación de etapas conserva los recursos y la contabilidad, y archiva los checkpoints dependientes antes de reabrir el pipeline. El historial de cada operación y la caché del broker evitan repetir generación por un reinicio de render.

## Composición y control

Los artefactos de entrada y las rutas se limitan a cada proyecto. Para HyperFrames se pasa el binario fijado, evitando resolver otro npm en tiempo de render. Para Remotion se reutiliza el composer y su lock. En atelier, OpenMontage prepara un área temporal de authoring que apunta a los archivos de proyecto. Evita ejecutar HTML, JS o React importados de fuentes sin revisar. Los renderizadores realizan procesamiento local y desactivan telemetría mediante el opt-out de upstream.

La salida técnica se valida mediante FFmpeg y ffprobe. El proceso comprueba H.264, presencia de pista de audio, dimensiones, FPS, duración y decodificación. El informe liga la revisión al hash del candidato. La aprobación creativa requiere fotogramas del proyecto y revisión del agente. Se conservan tanto la revisión inicial nativa como la evidencia de la revisión posterior. Si se interrumpe la entrega después del checkpoint, se recupera `final.mp4` desde el candidato con hash coincidente. El paso publish permite exclusivamente la exportación local y comprueba el hash, los artefactos y los entregables antes de cerrar el checkpoint. La validación ampliada de FFmpeg detecta clipping, desfase, intervalos negros, congelaciones y silencios; los intervalos creativos intencionales requieren una excepción explícita. La revisión debe vincular `review_candidate_sha256` y los hashes de los fotogramas inspeccionados. Los subtítulos de narración son obligatorios como SRT completo con tiempos reales. Los recursos creativos se instalan en rutas versionadas y se distinguen las declaraciones del agente de los recibos ejecutados.
