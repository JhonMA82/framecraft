# Referencia de comandos, configuración y entorno

Contrato de invocación:

- Los comandos imprimen JSON en stdout. Los errores van a stderr con prefijo `Frame Craft:`.
- Código de salida 0 en éxito y 2 en error. `framecraft doctor` devuelve 2 si falta FFmpeg,
  ffprobe, librsvg, libass o libx264.
- Las rutas de proyecto y archivo se resuelven desde el directorio actual salvo las que viven bajo
  `FRAMECRAFT_HOME`.

## Comandos globales

| Comando | Qué hace |
| --- | --- |
| `framecraft --version` | Versión instalada. |
| `framecraft doctor` | Herramientas locales, claves presentes (booleanas, nunca su valor), NVENC y runtimes de agentes. |
| `framecraft models` | Catálogo de modelos del broker (`data/catalog.json`). |
| `framecraft styles` | Catálogo de estilos: slug, nombre, técnicas y paleta. |
| `framecraft config [--file AJUSTES.json]` | Muestra la configuración global; con archivo, valida y fusiona. |
| `framecraft channel ID [--file CANAL.json]` | Muestra o escribe un canal. |
| `framecraft policy [--usd --cap MODELO=TOPE --provider --allow-fallback]` | Autorización del ledger `standing` de la ruta legada. |
| `framecraft prices MODELO [--seconds --text]` | Tarifa actual de un modelo; falla si la unidad es manual. |
| `framecraft transcribe AUDIO [--device auto\|cpu\|cuda]` | Transcripción local con Faster Whisper. |
| `framecraft reference VIDEO ID` | Perfil de referencia solo con FFmpeg (ruta legada). |
| `framecraft cost ID` | Informe del ledger del proyecto o lote; escribe `cost-report.json`. Sirve también para producciones nativas. |
| `framecraft cancel ID CLAVE` | Cancela un trabajo remoto `queued` con URL de cancelación. |
| `framecraft reconcile ID CLAVE --confirmed USD\|--rejected` | Cierra manualmente una reserva incierta o fallida. |
| `framecraft new INTENCIÓN [--name --channel --reference --duration --style --autonomy]` | Alta en el pipeline legado. |
| `framecraft run\|resume\|status\|approve\|estimate\|authorize\|regenerate\|edit-voice\|review\|inspect\|studio ID …` | Pipeline legado. Ver [legacy-plan](legacy-plan.md) y [migración](migration.md). |
| `framecraft batch ID ARCHIVO --channel` / `batch-run ID` | Lote del pipeline legado. |
| `framecraft demo --case science\|history\|editorial\|story` | Fixture local del pipeline legado; no gasta créditos. |

`framecraft cost`, `cancel` y `reconcile` operan sobre el ledger que comparten ambas rutas. Toma la
`key` completa del trabajo desde `framecraft cost ID`.

## Comandos nativos

| Comando | Etapa o efecto |
| --- | --- |
| `montage start ID INTENCIÓN` | Abre una producción en OpenMontage. Banderas: `--channel`, `--style SLUG`, `--renderer hyperframes\|remotion\|ffmpeg`, `--duration`, `--width`, `--height`, `--fps`, `--autonomy automatic\|assisted\|director`, `--reference PERFIL`. |
| `montage next ID` | Devuelve etapa, skill, contrato, `schema_dir`, herramientas, recursos creativos e incidencias. |
| `montage submit ID ARCHIVO` | Envía el artefacto de la etapa activa. Es un mapa nombre → objeto; en `compose` añade `final_review`, `creative_observations` y `review_candidate_sha256`; en `publish` es exactamente `{"local_export": true}`. |
| `montage approve ID` | Registra aprobación humana de una etapa en `awaiting_human`. |
| `montage authorize ID [--usd TOTAL --cap MODELO=TOPE --renderer --provider --allow-fallback --no-regeneration --hours --quality]` | Fija presupuesto, topes, proveedores, renderers, vencimiento y permisos. |
| `montage generate ID ARCHIVO` | Genera un recurso comercial; solo en `assets`. Campos: `slot`, `capability`, `prompt`, `text`, `seconds`, `aspect`, `image`, `audio`, `video`, `revision`. |
| `montage render ID` | Renderiza; solo en `compose`. |
| `montage inspect ID` | Valida el candidato y extrae seis fotogramas de revisión; solo en `compose`. |
| `montage registry ID BLOQUE` | Instala un bloque del catálogo en el workspace HyperFrames del proyecto. |
| `montage tool ID ARCHIVO` | Operaciones `lint`, `validate`, `inspect` o `check` de `hyperframes_compose`. |
| `montage creative-use ID ARCHIVO` | Registra consulta o aplicación de recursos; la aplicación exige evidencia local existente. |
| `montage creative-doctor` | Recursos creativos encontrados e incidencias. |
| `montage invalidate ID ETAPA` | Reabre una etapa y sus dependientes; exige autorización con regeneración. |
| `montage switch-renderer ID RENDERER` | Cambia el renderer y vuelve a `proposal` o `edit`; exige fallback y renderer autorizados. |
| `montage models` | Modelos usables por el broker y modelos nativos que declara OpenMontage. |
| `montage state ID` | Estado de Backlot en JSON. |
| `montage backlot [ID] [--serve]` | Abre Backlot; `--serve` lo mantiene en primer plano. |
| `montage doctor` | Checkout nativo, parche aplicado, pipelines, Remotion, HyperFrames y Backlot. |
| `montage studio ID` | Remotion Studio o preview de HyperFrames según el renderer; no edita artefactos. |
| `montage reference PERFIL [VIDEO] [--observations ARCHIVO]` | Mide una referencia (requiere HyperFrames) o registra la lectura cualitativa. |
| `montage batch ARCHIVO [--channel --group]` | Crea de 1 a 25 proyectos con ledger compartido. |

`next` y `start` no exigen autorización. Mientras hay etapa activa, `submit`, `approve`, `inspect`,
`render`, `registry`, `tool` e `invalidate` verifican un recibo ligado a la política vigente. Con el
pipeline terminado (`next` sin etapa), `registry`, `tool` e `invalidate` siguen exigiendo la política
y sus permisos, sin recibo de etapa. `generate` exige política pero no recibo.

### Archivo de intenciones del lote

```json
[
  {"id": "episodio-1", "intent": "Qué es una falla"},
  {"id": "episodio-2", "intent": "Cómo se mide un sismo"}
]
```

IDs únicos, de 1 a 64 caracteres en minúsculas, números y guiones, y que no existan. El resultado
incluye `group`, `projects` y `authorize_from`. Autoriza una sola vez desde ese ID.

## Configuración

Orden de fusión: valores por defecto → `config.json` global → canal → banderas del comando.
`config.json` y los canales viven en `FRAMECRAFT_HOME`. El archivo acepta `schema: 1` solo en la
configuración global; los canales no admiten `schema` ni `projects`, y ninguna ruta admite claves
desconocidas.

| Clave | Tipo y rango | Por defecto | Uso |
| --- | --- | --- | --- |
| `projects` | ruta de texto | `FRAMECRAFT_HOME/projects` | Raíz de proyectos; solo global. |
| `language` | texto | `es-MX` | Voz y pronunciación. |
| `region` | texto | `MX` | Metadato regional. |
| `voice` | texto | `Aria` | Voz del broker o ID de ElevenLabs. |
| `width`, `height` | entero par 240–3840 | 1080, 1920 | Formato; relación entre 0.35 y 3. |
| `fps` | entero 15–60 | 30 | Fotogramas por segundo. |
| `duration` | entero 3–600 | 60 | Duración objetivo en segundos. |
| `style` | `auto` o slug de `framecraft styles` | `auto` | Pipeline y renderer preferidos. |
| `autonomy` | `automatic`, `assisted`, `director` | `automatic` | Quién aprueba las etapas. |
| `renderer` | `auto`, `ffmpeg`, `hyperframes` | `auto` | Ruta legada; en nativo manda el estilo o `--renderer`. |
| `encoder` | `auto`, `cpu`, `nvenc` | `auto` | Ruta legada. |
| `transcription` | `auto`, `whisper`, `scene` | `auto` | Ruta legada. |
| `whisper_model` | texto | `small` | Modelo de transcripción. |
| `whisper_device` | `auto`, `cpu`, `cuda` | `auto` | Dispositivo de Whisper. |
| `models` | objeto | `{}` | Preferencia de modelo por capacidad. |
| `providers` | lista de `fal`, `elevenlabs` | `["fal"]` | Proveedores permitidos. |
| `budget_usd` | importe convertible a micro-USD | `"0"` | Ruta legada; el nativo usa `montage authorize`. |
| `retry_reserve_pct` | entero 0–95 | 15 | Porcentaje reservado para reintentos. |
| `regeneration` | booleano | `true` | Permite revisiones pagadas e invalidaciones. |
| `fallback` | booleano | `false` | Permite cambiar de modelo ante denegación inequívoca. |
| `min_quality` | entero 1–5 | 3 | Umbral mínimo por dimensión en la revisión creativa; también en el plan legado. |
| `authorization_hours` | entero 1–720 | 24 | Vigencia de la autorización. |
| `brand` | objeto | `{}` | Colores y marca; el canal gana sobre la referencia. |
| `editorial_rules` | lista de textos | `[]` | Reglas para el Director. |
| `audience`, `theme` | texto | vacío | Contexto editorial. |

## Entorno

| Variable | Efecto |
| --- | --- |
| `FRAMECRAFT_HOME` | Raíz de estado. Por defecto `~/.framecraft`. Se resuelve al importar. |
| `FRAMECRAFT_RELEASE_ROOT` | Directorio de la versión instalada; lo fija el lanzador. En el checkout apunta al repositorio. |
| `FRAMECRAFT_OPENMONTAGE` | Checkout de OpenMontage explícito; omite la verificación del parche gestionado. |
| `FRAMECRAFT_OPENMONTAGE_PYTHON` | Intérprete explícito del checkout nativo. |
| `FAL_KEY`, `ELEVENLABS_API_KEY` | Credenciales del broker. Solo las lee el proceso principal. |
| `PI_CODING_AGENT_DIR` | Destino de la skill de OMP cuando se instala. |

Los subprocesos de render y herramientas reciben un entorno sin variables que coincidan con
`KEY`, `TOKEN`, `SECRET`, `PASSWORD` o `AUTH`. El checkout de OpenMontage no admite `.env`.

`FRAMECRAFT_CLI_PATH` y `FRAMECRAFT_DOCS_PATH` no son variables de entorno del CLI: son marcadores
que el instalador sustituye dentro de la skill copiada.

## Rutas

```text
FRAMECRAFT_HOME/
  config.json                  preferencias globales
  channels/<id>.json           canales
  projects/                    producciones
    .billing/<scope>.sqlite3   ledger y política (proyecto o lote)
    <id>/project-manifest.json manifiesto de Frame Craft
    <id>/checkpoint_*.json     progreso canónico de OpenMontage
    <id>/artifacts/            artefactos de etapa
    <id>/history/              versiones e invalidaciones
    <id>/renders/              candidate.mp4 y final.mp4
    <id>/review-frames/<hash>/ fotogramas de la revisión vigente
  upstream/openmontage-<pin>/  checkout nativo con parche
  creative/<recurso>-<commit>/ biblioteca creativa fijada
  references/<perfil>/         perfiles medidos
  hyperframes/                 CLI fijada y Chromium
  whisper/                     entorno de transcripción
  versions/<release>/          código instalado por versión
  venvs/<release>/             entorno del CLI por versión
  bin/framecraft               lanzador
  installed-files.json         archivos gestionados por el instalador
  openmontage-runtime.json     marcador de commit y parche
```

## Instalador

| Bandera | Efecto |
| --- | --- |
| `--agents all\|omp\|codex\|claude\|opencode\|none` | Dónde copiar la skill. En OpenCode también instala el comando `/framecraft-director`. Por defecto `all`. |
| `--project-local DIR` | Instala las skills (y el comando de OpenCode) solo en ese workspace. |
| `--hyperframes` | Fuerza la preparación de HyperFrames y Chromium. |
| `--whisper` | Fuerza la instalación de Faster Whisper. |
| `--legacy-only` | Instala solo el CLI anterior; omite OpenMontage, HyperFrames y Whisper. |

Sin `--legacy-only`, el instalador aprovisiona todo. Requiere Git, uv, Node 22+ y FFmpeg con
ffprobe, librsvg, libass y libx264.

## Verificación

```bash
uv run --locked python -m unittest discover -s tests -v
uv run --locked python scripts/acceptance.py
```

La suite unitaria usa transportes simulados para proveedores. `scripts/acceptance.py` exige la
instalación nativa completa, falla si falta un runtime o si una prueba se omite, y no certifica
proveedores comerciales ni calidad creativa.
