# Informe de entrega — estado verificado

Alcance de este informe: la entrega verificada en `main`, commit
`7089c170863aafc0709758865c935819146d6da3` (2026-11-27). Sustituye a borradores anteriores que
citaban una rama local no publicada, un ZIP de evidencia y ocho producciones que no están en este
repositorio.

## Qué hay en este checkout

| Commit | Contenido |
| --- | --- |
| `f293764` | Frame Craft 1.0.0: CLI, pipeline propio, ledger, broker y contratos. |
| `ab5184b` | Integración de la ruta nativa con OpenMontage fijado y parcheado. |
| `7089c17` | Consolidación de la validación nativa y del empaquetado de entrega. |

Evidencia incluida:

| Archivo | Contenido | Comprobación |
| --- | --- | --- |
| `evidence/test-results.txt` | Suite unitaria | 17 pruebas OK en 33,286 s, con transportes de proveedor simulados. |
| `evidence/linux-doctor.json` | Diagnóstico local | Linux, Python 3.12.14, FFmpeg 7.1.5, librsvg/libass/libx264 presentes, HyperFrames y Faster Whisper instalados, NVENC falso y ninguna clave cargada. |
| `evidence/science-hyperframes.mp4` | Muestra HyperFrames | ffprobe: 480×854, 24 fps, 12 s, H.264 con audio AAC. |
| `evidence/science-quality.json` | Informe de la muestra | Validación técnica `passed`, diez puntuaciones creativas y marca `fixture: true`. |
| `evidence/science-cost.json` | Ledger de la muestra | Cero trabajos y cero USD: producción local. |
| `evidence/science-subtitles.srt` | Subtítulos | Tiempos medidos por transcripción local. |
| `evidence/science-contact-sheet.png` | Hoja de contactos | Fotogramas de la muestra. |
| `evidence/whisper-cpu-words.json` | Transcripción | Salida por palabra en CPU. |

La muestra es un fixture técnico de 12 segundos. Valida el circuito completo de composición,
render, inspección, subtítulos y coste local; no demuestra calidad de producción a 1080×1920.

## Qué cambió respecto a la implementación anterior

| Área | Implementación anterior | Implementación actual |
| --- | --- | --- |
| Motor principal | Pipeline Python de Frame Craft y plan propio. | El Director abre las producciones nuevas en OpenMontage. Manifiestos, esquemas, etapas y checkpoints son de upstream. La ruta anterior recupera proyectos legados. |
| Seguimiento | Estado propio de la CLI. | Backlot lee los mismos proyectos y checkpoints. La UI distingue autorización previa de aprobación humana. |
| Composición | Capas simples en HyperFrames y FFmpeg. | Composición atelier con Remotion y HyperFrames mediante herramientas de OpenMontage: registry, timelines, diagramas, gráficos, mapas y secuencias. |
| Coste | Ledger transaccional y catálogo propio. | Se conserva el ledger, incluidos los casos inciertos y el polling. Se añaden rutas con construcción de carga nativa de OpenMontage. Ninguna herramienta nativa del worker recibe claves. |
| Bibliotecas | Paletas y descripciones. | Checkout por recurso y commit, con licencias, resolución verificada y registro de aplicación declarada. |
| Referencias y QA | Métricas básicas y ficha. | Cortes, eventos, contraste, color y transitorios por HyperFrames; interpretación documentada; revisión ligada al hash del render. |

## Qué no incluye este checkout

- Las ocho producciones citadas en borradores anteriores no están incluidas ni enlazadas. Solo se
  conserva la muestra HyperFrames de `evidence/`.
- No hay ZIP de evidencia.
- No se hicieron solicitudes comerciales reales: los proveedores se simulan en las pruebas y el
  doctor confirma que no hay claves cargadas.
- CUDA y NVENC no están validados: `linux-doctor.json` registra `nvenc: false`.
- `scripts/acceptance.py` no tiene evidencia de ejecución en este checkout; requiere la instalación
  nativa completa.

## Reproducir la verificación

```bash
uv run --locked python -m unittest discover -s tests -v
uv run --locked python scripts/acceptance.py   # requiere instalación nativa completa
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate \
  -show_entries format=duration -of json evidence/science-hyperframes.mp4
```
