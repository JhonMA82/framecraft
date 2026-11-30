# Flujo completo de una producción

Esta página recorre el camino entero: desde la instalación hasta la entrega, el lote y la
conciliación de una reserva incierta. Para la lista exhaustiva de banderas y claves, consulta
la [referencia](reference.md). Para el contrato de artefactos y composición, la
[skill del Director](../skills/framecraft-director/SKILL.md) y sus
[referencias de runtime](../skills/framecraft-director/references/runtime.md).

Responsabilidades:

| Actor | Decide | Ejecuta |
| --- | --- | --- |
| Usuario | Intención, alcance creativo, presupuesto, aprobación humana | Nada obligatorio; puede invocar la CLI |
| Agente anfitrión | Artefactos de cada etapa, selección de recursos, revisión | `framecraft montage …` |
| Frame Craft | Política de gasto, reservas, recibos, ledger | Broker, ledger y recibos |
| OpenMontage | Etapas, checkpoints, render | Pipelines, Backlot, renderizadores |

## 0. Preparación

```bash
uv run --locked install.py          # instala CLI, OpenMontage, HyperFrames, Remotion y Whisper
framecraft doctor                   # herramientas locales y presencia de claves (sin imprimirlas)
framecraft montage doctor           # checkout nativo, pipelines y renderizadores
framecraft config                   # preferencias efectivas
framecraft channel mi-canal --file canal.json
```

`doctor` termina con código 2 si falta FFmpeg, ffprobe, librsvg, libass o libx264. El doctor
nativo confirma el commit fijado, los runtimes (pipelines, Remotion, HyperFrames, Backlot) y que
los archivos del parche sigan intactos. Cada ejecución gestionada repite esa comprobación antes de
usar el checkout.

Dos claves de configuración no gobiernan la producción nativa y conviene saberlo antes:

- `budget_usd` pertenece a la ruta legada. El presupuesto de una producción nativa se fija con
  `montage authorize`.
- `renderer` pertenece a la ruta legada. En una producción nativa el renderer lo elige el estilo,
  salvo que pases `--renderer` al abrir.

## 1. Abrir la producción

```bash
framecraft montage start ID "intención" --channel mi-canal --style science-3d
```

Opcionales: `--renderer hyperframes|remotion|ffmpeg`, `--duration`, `--width`, `--height`, `--fps`,
`--autonomy automatic|assisted|director`, `--reference PERFIL`.

- `--style` acepta los slugs de `framecraft styles`. Sin `--style`, se usa el de la configuración;
  `auto` elige por palabras de la intención. La tabla de [estilos](creative-library.md) mapea cada
  nombre a su slug.
- `--autonomy` decide quién aprueba. El valor por defecto es `automatic`: el recibo delegado
  acredita el permiso inicial y no hay parada humana. `assisted` se detiene en `idea` y `proposal`;
  `director` respeta las compuertas que declara el pipeline.
- `--reference` exige un perfil medido antes con `montage reference` (sección 6).
- Abrir no gasta y no requiere autorización. `next` tampoco.

## 2. Autorizar el gasto

```bash
framecraft montage models
framecraft montage authorize ID --usd 40 \
  --cap native-flux=5 --cap native-kling=20 --cap voice-fal=3 \
  --renderer remotion --hours 48
```

La autorización fija, para el proyecto o para todo el lote:

- presupuesto total y tope por modelo y por petición;
- proveedores permitidos (`--provider fal|elevenlabs`);
- si se admite fallback ante una denegación inequívoca (`--allow-fallback`);
- si se admite regenerar recursos pagados (`--no-regeneration` lo desactiva);
- reserva para reintentos (`retry_reserve_pct`, 15 % por defecto);
- renderers y pipelines cubiertos;
- vencimiento (`--hours`, 24 h por defecto).

Un proyecto enteramente local se autoriza con `--usd 0` y sin topes. La autorización se registra
en el ledger del alcance: `.billing/project-ID.sqlite3` o `.billing/batch-GRUPO.sqlite3`, dentro
del directorio de proyectos.

El usuario concede; el agente registra. Cualquier cambio material de alcance exige una autorización
nueva. Reautorizar cambia la huella de la política e invalida los recibos en vuelo: hazlo antes de
que los miembros del lote empiecen una etapa, no a mitad.

## 3. Recorrer las etapas

```bash
framecraft montage next ID
```

Devuelve la etapa activa, su skill, su contrato, `schema_dir`, herramientas, recursos creativos y
`creative_issues` (capacidades que no están instaladas). El agente lee el esquema de upstream y
prepara un archivo con un mapa de artefactos:

```json
{
  "nombre_del_artefacto": {"version": "1.0", "...": "campos del esquema"}
}
```

```bash
framecraft montage submit ID artefacto.json
framecraft montage next ID
```

En `assisted` (etapas `idea`/`proposal`) y en `director` (etapas con compuerta humana), `submit`
deja la etapa en `awaiting_human`. El usuario revisa y se registra la aprobación con:

```bash
framecraft montage approve ID
```

Reglas del bucle:

- El artefacto lo escribe el agente; no se envía una ficha sin elaborar.
- Los recursos creativos se registran con `montage creative-use ID registro.json`. Es una
  declaración del agente con evidencia local, no una prueba automática.
- `submit`, `approve`, `inspect`, `render`, `registry`, `tool` e `invalidate` verifican un recibo
  de la etapa activa contra la política vigente. Cuando el pipeline ya terminó no hay etapa activa:
  `registry`, `tool` e `invalidate` siguen exigiendo la política y sus permisos (`regeneration`,
  `fallback`), pero no un recibo de etapa. Si la política cambió, el comando falla y se reintenta:
  genera un recibo nuevo.

## 4. Generar recursos comerciales

Solo en la etapa `assets`:

```bash
framecraft montage generate ID recurso.json
```

El contrato acepta `slot`, `capability`, `prompt`, `text`, `seconds`, `aspect`, `image`, `audio`,
`video` y `revision`. Frame Craft elige un modelo autorizado, consulta tarifa, reserva antes de
enviar y guarda el resultado bajo `assets/`. La clave del trabajo es el hash de proyecto, slot con
revisión, modelo, payload y voz; un reinicio no duplica el envío.

Una revisión pagada usa un entero `revision` y requiere que la autorización permita regenerar. Si
el envío queda en estado incierto, no se reenvía: se concilia (sección 8).

## 5. Componer, revisar y entregar

```bash
framecraft montage render ID     # solo en compose; produce renders/candidate.mp4
framecraft montage inspect ID    # informe técnico y seis fotogramas ligados al hash
framecraft montage backlot ID    # seguimiento
```

En `edit` se preparan las decisiones de montaje y la composición (Remotion original, atelier o
HyperFrames). El renderer del montaje debe coincidir con el autorizado. `inspect` comprueba
H.264/AAC, dimensiones, FPS, duración, decodificación, clipping, desfase, intervalos negros,
congelaciones y silencios.

La revisión creativa se envía con `submit` en `compose`. El archivo incluye `final_review` con
`status: "pass"`, `issues_found` vacío, `output_path` apuntando a `renders/candidate.mp4` y al menos
cuatro rutas en `checks.visual_spotcheck.frame_paths` tomadas de `review-frames/<hash>/`;
`creative_observations` con las diez claves puntuadas y evidencia; y `review_candidate_sha256` con
el hash del candidato actual. Un hash ausente o de otro render se rechaza. Los intervalos
intencionales se declaran antes de renderizar en
`edit_decisions.metadata.framecraft_quality_exceptions`; no se usan para ocultar defectos.

```bash
framecraft montage submit ID publish.json     # {"local_export": true}
```

`publish` solo admite exportación local y exige `renders/final.mp4` con el hash aprobado. El
paquete se escribe antes de cerrar el checkpoint: `production-manifest.json`, guion, descripción,
storyboard, fuentes, procedencia, coste, calidad, portada y subtítulos cuando correspondan.

Para corregir una etapa ya completada:

```bash
framecraft montage invalidate ID compose
```

Archiva los checkpoints y artefactos dependientes en `history/` y reabre el pipeline. Exige que la
autorización permita regenerar. Para cambiar de renderer: `montage switch-renderer ID RENDERER`,
también dentro de la autorización y solo si el fallback está permitido.

## 6. Referencias

```bash
framecraft montage reference PERFIL video.mp4
framecraft montage reference PERFIL --observations lectura.json
framecraft montage start ID "intención" --reference PERFIL
```

La medición combina FFmpeg y `hyperframes measure`: hoja de contactos, cortes, paleta, loudness,
eventos y ritmo. Requiere HyperFrames instalado. La lectura cualitativa se registra aparte
(`structure`, `camera`, `transitions`, `composition`, `type`, `lighting`, `sound`, `music`,
`effects`, `sync`, `motion`, `subtitles`, `adaptation`). `start --reference` conserva el perfil y
la paleta sugerida; el canal gana sobre la sugerencia. El ritmo y el tratamiento los aplica el
Director al storyboard, no una transformación automática.

## 7. Lote

```bash
framecraft montage batch intenciones.json --channel mi-canal --group serie-1
```

El archivo es una lista de 1 a 25 objetos:

```json
[
  {"id": "episodio-1", "intent": "Qué es una falla"},
  {"id": "episodio-2", "intent": "Cómo se mide un sismo"}
]
```

Los IDs deben ser únicos y no existir. El lote comparte canal, ledger y política; autoriza una vez
desde el ID que devuelve `authorize_from`. El límite acumulado cubre todas las solicitudes del
grupo. Los proyectos se conducen uno a uno con `next`/`submit`.

## 8. Dinero incierto y conciliación

```bash
framecraft cost ID
framecraft cancel ID CLAVE
framecraft reconcile ID CLAVE --confirmed 1.25
framecraft reconcile ID CLAVE --rejected
```

`cost` escribe y muestra el informe del ledger: trabajos, estimado, confirmado, reservado, rechazos
y estimación superior de importes desconocidos. Toma la `key` completa del trabajo desde ese
informe.

Estados: `submitting`, `queued`, `uncertain`, `delivered`, `failed-unknown`, `rejected`.

- `queued` con acuse remoto se reanuda sondeando; no se reenvía.
- `uncertain` o `failed-unknown` retienen el importe. No se reenvía el mismo recurso hasta
  conciliar.
- `cancel` solo aplica a un trabajo `queued` con URL de cancelación.
- `reconcile --confirmed USD` cierra como entregado con coste confirmado;
  `--rejected` lo cierra con coste cero.

## 9. Seguimiento

- `framecraft montage state ID` devuelve el estado que sirve Backlot.
- `framecraft montage backlot ID` abre la interfaz; `--serve` la mantiene en primer plano.
- `framecraft montage studio ID` abre Remotion Studio o el preview de HyperFrames según el
  renderer. No edita los artefactos canónicos: esos son JSON bajo el proyecto.

## 10. Actualizar

```bash
uv run --locked install.py
```

El instalador copia una versión nueva bajo `FRAMECRAFT_HOME/versions/`, prepara su entorno y
apunta el ejecutable a ella. Los proyectos, canales, referencias y el ledger no se mueven. El
checkout de OpenMontage está fijado a un commit y a un parche: si la revisión o el parche cambian,
se crea un checkout nuevo y el anterior se conserva. Para proyectos anteriores a esta integración,
la [guía de migración](migration.md) cubre la detección, la reutilización y el respaldo.

## 11. Cuando algo falla

Los comandos imprimen JSON en stdout; los errores van a stderr con prefijo `Frame Craft:` y código
2. `doctor` devuelve 2 si el entorno local está incompleto. El detalle de códigos, banderas y
variables está en la [referencia](reference.md).
