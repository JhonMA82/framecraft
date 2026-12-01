# Frame Craft

Harness personal para dirigir producciones audiovisuales con OMP, Codex, Claude Code y OpenCode. Frame Craft conserva tus preferencias, prepara la autorización y coordina al agente. OpenMontage ejecuta sus propios pipelines, checkpoints y herramientas de composición. Backlot permite seguir cada producción.

## Instalación

En Linux o WSL, prepara Git, uv, Node 22+ y FFmpeg con ffprobe, libass, librsvg y libx264. El paquete requiere Python 3.12 en los entornos que prepara uv. En Debian compatible, el paquete de sistema es `ffmpeg`. Desde este checkout:

```bash
uv run --locked install.py
```

El instalador aprovisiona OpenMontage, Backlot, HyperFrames, Remotion, Chromium, Faster Whisper y recursos creativos fijados. El paso inicial descarga dependencias. Usa el ejecutable impreso por el instalador o añádelo al PATH. `--agents omp` instala solo la skill de OMP; `--agents opencode` instala la skill y el comando de OpenCode. `--project-local DIR` permite limitar el descubrimiento a un workspace. `--legacy-only` instala solo el CLI anterior; `--hyperframes` y `--whisper` fuerzan esos componentes.

```bash
framecraft doctor
framecraft montage doctor
framecraft montage backlot
```

## Primer video

Configura `FAL_KEY` en el entorno de la sesión que usará el broker. Crea una sesión de OMP e invoca `/skill:framecraft-director` o escribe la intención de forma natural. En Codex usa `$framecraft-director`, en Claude Code `/framecraft-director` y en OpenCode `/framecraft-director` o lenguaje natural.

> Crea un explicativo vertical de un minuto sobre la circulación de la sangre. Usa diagramas con movimiento y narra en español mexicano.

Antes de gastar, el Director presenta el alcance y registra `framecraft montage authorize ID --usd TOTAL --cap MODELO=TOPE`. La autonomía por defecto es `automatic`; abre con `--autonomy assisted` o `--autonomy director` si quieres aprobar etapas. El Director prepara la estrategia y registra la autorización inicial que hayas concedido. Los pasos creativos, JSON, selección de herramientas y composición son internos al flujo del agente. El resultado aprobado aparece en `renders/final.mp4`. Backlot permite inspeccionar guion, storyboard, progreso, costes y recursos. Los artefactos y la composición editable permanecen en el proyecto.

## Operación

- `framecraft montage next ID` recupera el siguiente paso nativo.
- `framecraft montage submit ID ARCHIVO` envía el artefacto de la etapa activa.
- `framecraft montage backlot ID` abre la producción; `--serve` permite mantener Backlot en primer plano.
- `framecraft cost ID` muestra el ledger; `framecraft reconcile ID CLAVE --confirmed USD|--rejected` cierra una reserva incierta.
- `framecraft styles` lista los estilos y sus slugs para `--style`.
- `framecraft montage studio ID` abre el Studio del renderizador cuando el proyecto contiene su composición.
- `framecraft montage models` muestra los modelos y rutas disponibles.
- `framecraft montage reference PERFIL VIDEO` mide una referencia audiovisual local.
- `framecraft channel CANAL --file AJUSTES.json` y `framecraft config` conservan preferencias.

La preparación de proyectos nuevos y series usa `montage start` o `montage batch`. Las producciones que ya existían conservan los comandos anteriores (`run`, `resume`, `regenerate`) y sus archivos; su contrato está en el [pipeline legado](docs/legacy-plan.md). Reejecuta el instalador desde la revisión nueva para actualizar sin mover el directorio de proyectos.

## Documentación y pruebas

- [Flujo completo](docs/flow.md): instalación, alta, autorización, etapas, lote, conciliación y actualización.
- [Migración y respaldo](docs/migration.md): proyectos legados y copia de `FRAMECRAFT_HOME`.
- [Referencia](docs/reference.md): comandos, banderas, configuración, entorno y rutas.
- [Procedimientos y recuperación](docs/operations.md)
- [Validación comercial explícita](docs/validation-real.md)
- [Biblioteca creativa](docs/creative-library.md)
- [Contratos de ejecución](docs/architecture/runtime-contracts.md)
- [Auditoría](docs/architecture/upstream-audit.md), [integraciones](docs/architecture/upstream-integration-matrix.md) e [informe de entrega](docs/delivery-report.md)
- [Matriz de aceptación (histórica)](docs/acceptance-v1.md) y [contrato de correcciones](docs/closure-patch.md)
- [Pipeline legado](docs/legacy-plan.md) y [decisiones de arquitectura](docs/architecture/decisions.md)

Ejecuta `uv run --locked python -m unittest discover -s tests -v`. Para aceptación de ingeniería estricta sin APIs de pago, ejecuta `uv run --locked python scripts/acceptance.py`; falla si faltan los runtimes o se omiten pruebas. Las pruebas nativas se habilitan cuando `FRAMECRAFT_HOME` apunta a una instalación completa. El programa `examples/native_showcase.py` genera las muestras locales con los renderizadores instalados. Los tests de proveedores comerciales utilizan respuestas simuladas.
