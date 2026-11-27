# Consolidación de la ruta nativa — contrato de correcciones

Esta modificación preserva OpenMontage y el broker/ledger existentes. No sustituye los renderizadores ni el runtime de agentes.

## Entrega local

El Director obtiene `render_report.metadata.framecraft_quality` después de `framecraft montage render ID` o `inspect ID`. Los errores técnicos o intervalos inesperados bloquean la aceptación. Se conservan las mediciones de FFmpeg y seis imágenes ligadas al hash del candidato.

Cuando un intervalo negro, congelado o silencioso sea deliberado, regístralo en el objeto `edit_decisions.metadata.framecraft_quality_exceptions`, antes de renderizar. Ejemplo para un fundido intencional, que debe corresponder a la evidencia real:

```json
{"black":[{"start":29.4,"end":30,"reason":"Fundido deliberado de cierre"}]}
```

No utilices excepciones para ocultar fallos. La medición técnica de audio/subtítulos no demuestra inteligibilidad, cobertura fonética ni sincronización semántica: el agente debe revisarlas. Si hay narración, declara un SRT completo de tiempos medidos como asset de tipo `subtitle`. Si hay múltiples pistas, indica la seleccionada en `edit_decisions.subtitles.source`. No uses `metadata.framecraft_subtitles` en una composición HyperFrames con subtítulos incrustados en el HTML: la pista SRT puede declararse solamente en el manifiesto para su entrega.

Al enviar la revisión creativa, incluye `review_candidate_sha256`, `creative_observations` y `final_review`. El último debe indicar la ruta del candidato y al menos cuatro rutas de los fotogramas devueltos por la inspección vigente. No inventes una revisión ni reutilices una de otro render.

Al enviar `{"local_export":true}` en publish, el worker genera el paquete completo a partir de los artefactos canónicos. Se escribe `production-manifest.json` al final. Si el empaquetado falla, no avanza el checkpoint. Los informes y el manifiesto contienen hashes; los recursos sin licencia declarada quedan identificados como tales, no reciben una licencia inventada. Para proyectos nativos anteriores sin el nuevo informe técnico, reabre compose y vuelve a renderizar; los proyectos legados siguen usando su pipeline anterior.

## Biblioteca creativa

`framecraft montage creative-doctor` devuelve los recursos encontrados y las incidencias. El instalador usa un checkout por ID y commit, preservando versiones anteriores. La resolución comprueba el commit y la presencia de los archivos indexados. `montage next` limita las sugerencias por estilo y etapa. La clasificación `knowledge-only` significa material de dirección, no una afirmación de que sus motores o servicios estén instalados.

El agente puede registrar una aplicación concreta en `montage creative-use ID ARCHIVO.json`:

```json
[
  {"id":"video-shotcraft","resource":"references/shots/camera/depth-layer-moves.md","action":"applied","notes":"La composición usa dos capas con profundidad y velocidades diferenciadas.","scenes":["s1"],"evidence":"editable-project/index.tsx"}
]
```

La operación comprueba que el recurso corresponda a la etapa y que la evidencia declarada exista en el proyecto. El registro es una declaración del agente, no una prueba automática de comprensión. Los recibos del worker registran llamadas efectivas a render, registry y tool sin atribuirles por ello calidad artística.

## Pruebas

Desde el checkout corregido: `uv run --locked python scripts/acceptance.py`. El modo estricto precomprueba la instalación, resuelve los recursos y considera fallo cualquier prueba omitida. Es una suite de ingeniería, no una certificación de todos los estilos, de los proveedores comerciales o de las capacidades creativas del agente.
