# Frame Craft

*From idea to screen.*

Un harness personal de producción audiovisual. El agente investiga, escribe, dirige y revisa. Frame Craft guarda el proyecto, aplica la autorización de gasto y ejecuta la narración, medios, composición y entrega. La salida inicial es un MP4 vertical en es-MX y se puede ajustar a horizontal o cuadrado.

## Instalar

Base verificada en Linux x86-64 con Python 3.12 y FFmpeg 7.1.5. Usa Linux o WSL con un FFmpeg que incluya **ffprobe, librsvg, libass y libx264**. El proyecto usa **uv** como gestor de Python y dependencias: `.python-version` fija 3.12, `pyproject.toml` declara 3.11–3.13 y `uv.lock` conserva la resolución. El núcleo no tiene dependencias externas. En Debian 13 o derivadas que empaqueten estos filtros:

```bash
sudo apt install ffmpeg fonts-dejavu-core
curl -LsSf https://astral.sh/uv/install.sh | sh   # o el paquete uv de tu distribución
uv run install.py
```

`uv run` prepara el entorno del checkout con Python 3.12; `install.py` aprovisiona `$HOME/.framecraft/venv` con uv, instala ahí el paquete y escribe el lanzador. Si falta Python 3.12, uv lo descarga. Si FFmpeg y uv ya están disponibles, basta el último comando. Para timestamps por palabra y Studio local instala ambos componentes en una sola invocación, con Node 22+ y npm:

```bash
uv run install.py --whisper --hyperframes
```

El instalador imprime la ruta del ejecutable. Usa esa ruta o añade `$HOME/.framecraft/bin` al PATH. `--agents omp` instala solo en OMP. `--project-local DIR` limita el descubrimiento a ese proyecto. Las instalaciones personales usan las rutas oficiales de descubrimiento de OMP, Codex y Claude Code. En Windows el lanzador es `framecraft.cmd`; usa WSL si la distribución nativa de FFmpeg carece de librsvg. macOS y Windows nativo quedan sujetos a verificar el build de FFmpeg y Chrome/Whisper de la plataforma.

```bash
framecraft doctor
framecraft demo --case science
```

La muestra offline crea `candidate.mp4` con voz sintética Flite en inglés, rótulos en español y recursos locales. Requiere FFmpeg con filtro `flite`. El diagnóstico muestra si está presente.

Para trabajar desde el checkout sin instalar el lanzador:

```bash
uv sync
uv run framecraft demo --case science
uv run python -m unittest discover -s tests -v
```

## Primer vídeo

1. Configura `FAL_KEY` en el entorno de la sesión. Consulta [la guía de validación real](docs/validation-real.md) para verificar credenciales, costes y capacidades.
2. Abre una nueva sesión de OMP, Codex o Claude Code y pide: «Crea un vídeo vertical de 60 segundos sobre cómo funciona un terremoto. Usa narración en español mexicano, diagrama de la falla y montaje documental».
3. Si existe una política vigente, la skill ejecuta la producción dentro de esa autorización. Para la primera autorización, el Director prepara el plan y muestra la exposición antes de que decidas el límite. Define una voz mexicana de preferencia cuando el proveedor la ofrezca.
4. Recibe `final.mp4`, portada, subtítulos, guion, storyboard, fuentes, texto para publicar, proyecto editable, procedencia, costes y reporte de calidad.

En OMP puedes escribir la petición naturalmente o invocar `/skill:framecraft-director`. En Codex selecciona `$framecraft-director` o escribe la petición. En Claude Code invoca `/framecraft-director` o deja que la detecte automáticamente. La skill usa la ruta absoluta al CLI instalada y respeta los permisos del anfitrión.

## Producir y recuperar

| Comando | Resultado |
| --- | --- |
| `framecraft config [--file AJUSTES.json]` | Muestra o actualiza preferencias persistentes. |
| `framecraft channel CANAL --file CANAL.json` | Guarda preferencias de voz, público, estilo, formato, marca, presupuesto y reglas editoriales. |
| `framecraft reference VIDEO PERFIL` | Perfil editable con cortes estimados, paleta, volumen y hoja de contactos. |
| `framecraft new "Intención" --channel CANAL --reference PERFIL` | Guarda la intención, valores efectivos y sugerencia de paleta de referencia. |
| `framecraft run ID` | Renderiza el plan y crea el candidato técnico para revisar. |
| `framecraft status ID`, `framecraft resume ID` | Consulta o retoma la producción. |
| `framecraft inspect ID` | Extrae fotogramas para revisión creativa. |
| `framecraft review ID REVISION.json` | Publica `final.mp4` local si las dos revisiones pasan. |
| `framecraft regenerate ID ESCENA [--voice]` | Repite el recurso visual de la escena o la voz. El montaje final se recompone. |
| `framecraft edit-voice ID ESCENA AUDIO` | Importa voz local autorizada y recompone. |
| `framecraft studio ID ESCENA` | Abre HyperFrames Studio para una composición por escena. |
| `framecraft batch LOTE ARCHIVO.json --channel CANAL` y `framecraft batch-run LOTE` | Crea producciones y ejecuta sus planes. La autorización registrada en un proyecto cubre su lote. |
| `framecraft models`, `framecraft styles` | Catálogo versionado de proveedores y perfiles creativos. |

El CLI recibe `plan.json` generado por el agente. Consulta el [contrato](skills/framecraft-director/references/production.md) para construirlo o editarlo. Cada producción conserva todos sus archivos en el directorio de proyectos configurado. La aprobación creativa de los modos `assisted` y `director` se registra con `approve ID`: en asistido afecta dirección inicial y en director el plan completo. El automático inicia trabajo de pago solo después de una autorización financiera explícita.

## Actualizar

Descomprime la versión nueva y ejecuta `uv run install.py` con las mismas opciones. La nueva versión usa otra carpeta de binarios y conserva proyectos, perfiles, autorizaciones y configuración schema 1 bajo `FRAMECRAFT_HOME`. El instalador rechaza colisiones con archivos ajenos. El mismo comando se puede repetir.

## Documentación

- [Configuración, formatos, canales y recuperación](docs/operations.md)
- [Validación explícita con APIs reales](docs/validation-real.md)
- [Biblioteca creativa](docs/creative-library.md)
- [Auditoría de upstream](docs/architecture/upstream-audit.md) y [decisiones](docs/architecture/decisions.md)
- [Cierre y evidencias](docs/delivery-report.md)

Pruebas de ingeniería sin credenciales en el repositorio: `uv run python -m unittest discover -s tests -v`.
