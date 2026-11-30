# Migración y respaldo

Frame Craft conserva dos rutas: las producciones nuevas usan OpenMontage (`montage`) y los
proyectos anteriores usan el pipeline propio. **No existe conversión en sitio**: migrar significa
seguir el proyecto legado o recrearlo en la ruta nativa reutilizando sus fuentes. Esta guía cubre
ambas cosas y el respaldo de `FRAMECRAFT_HOME`.

## 1. Qué tipo de proyecto tienes

```bash
framecraft status ID
framecraft montage next ID
```

- Si `montage next` devuelve etapa, contrato y `schema_dir`, es **nativo**.
- Si responde «Este proyecto conserva su formato legado», es **legado**.
- En el manifiesto, un proyecto nativo tiene la clave `montage` (pipeline y renderer). Uno legado
  tiene `state` y `checkpoint`, y no tiene `montage`.

| Aspecto | Legado | Nativo |
| --- | --- | --- |
| Manifiesto | `state`/`checkpoint` propios | `montage` con pipeline y renderer |
| Progreso | `project-manifest.json` y `plan.json` | checkpoints de OpenMontage |
| Comandos | `new`, `run`, `resume`, `review` | `montage start`, `next`, `submit`, `publish` |
| Seguimiento | `status`, `quality-report.json`, `inspect` | Backlot y `montage state` |
| Dinero | ledger en `.billing` | el mismo ledger, con política y recibos |

Ambas rutas comparten el directorio de proyectos (`FRAMECRAFT_HOME/projects` por defecto, o la clave `projects` de `config.json`) y `framecraft cost ID`.

## 2. Opciones

| Situación | Recomendación |
| --- | --- |
| Producción a medias o entregada | Seguir en legado; no se toca. |
| Rehacer o continuar con la ruta nueva | Recrear con un ID nuevo y reutilizar fuentes. |
| Archivo histórico | Dejar el proyecto legado de solo lectura y conservar su ledger. |

Nunca copies `project-manifest.json`, checkpoints ni artefactos entre rutas: los esquemas no
coinciden. Tampoco reutilices el ID: `montage start` crea el directorio con `exist_ok=False`.

## 3. Seguir un proyecto legado

```bash
framecraft status ID
framecraft estimate ID --cap flux=5 --cap voice-fal=3 --live
framecraft authorize ID --usd 20 --cap flux=5 --cap voice-fal=3
framecraft approve ID                  # aprobación creativa si usas autonomía assisted o director
framecraft run ID                      # reconstruye desde el plan
framecraft resume ID                   # continúa; no hace nada si está completo o en revisión
framecraft inspect ID --count 8        # fotogramas a review-frames/
framecraft review ID revision.json     # valida y, si pasa, mueve candidate.mp4 a final.mp4
```

Usa los nombres del catálogo legado (`framecraft models`) y autoriza un tope por cada capacidad
que use el plan: imagen, voz, vídeo, etc.

### Estados y checkpoints

Estados: `planning`, `running`, `awaiting-review`, `blocked`, `changes-required`, `complete`.
Checkpoints: `intent`, `planning`, `narration`, `assets-and-synchronization`, `composition`,
`technical-review`, `creative-review`, `export`. `status` muestra ambos. Un error deja `blocked`
con el motivo en `details.error`; una revisión que no pasa deja `changes-required`.

El agente escribe `plan.json` —con el contrato de [legacy-plan.md](legacy-plan.md)— antes de
`approve` o `run`. En `director`, `approve` hashea el plan y los settings completos; en `assisted`,
solo estilo, título, hook y dirección. Si cambias los campos cubiertos, la aprobación deja de
valer. Con `automatic` no se pide aprobación creativa.

Detalles que importan:

- `resume` solo es no-op si el estado es `complete` o `awaiting-review`.
- `run` vuelve a ejecutar: mueve `final.mp4` y `candidate.mp4` a `previous-*.mp4`.
- La revisión exige las diez puntuaciones, `notes`, `reviewer` y `critical`; el contrato está en
  [legacy-plan.md](legacy-plan.md).
- `regenerate ID ESCENA` sube la revisión y reconstruye; `edit-voice ID ESCENA ARCHIVO` sustituye
  una voz importada.
- `studio ID ESCENA` abre el preview de HyperFrames de esa escena.
- Un lote legado se crea con `batch ID ARCHIVO --channel` y se ejecuta con `batch-run ID`.

Backlot comparte el directorio de proyectos y lista también los legados, pero sin tablero de
checkpoints (`No pipeline state`). Para conducir y revisar uno legado usa `status`,
`quality-report.json`, `inspect` y los archivos del proyecto.

## 4. Recrear en la ruta nativa

1. **Cierra el dinero** del proyecto legado: `framecraft cost ID`, concilia lo incierto (sección 5)
   y conserva el proyecto original.
2. **Copia las fuentes** a una carpeta fuera del proyecto nuevo: `plan.json`, `inputs/`, `assets/`,
   `final.mp4`, `quality-report.json`. Son material de partida, no artefactos nativos.
3. **Mide la referencia** si quieres heredar ritmo y paleta:

   ```bash
   framecraft montage reference heredado "$FRAMECRAFT_HOME/projects/ID/final.mp4"
   framecraft montage reference heredado --observations lectura.json
   ```

   La primera ruta es la de por defecto; si `projects` apunta a otro sitio, usa esa. Requiere
   HyperFrames instalado; si falta, ejecuta el instalador completo.

4. **Abre un ID nuevo**:

   ```bash
   framecraft montage start NUEVO "la misma intención" --style science-3d --reference heredado
   framecraft montage authorize NUEVO --usd 20 --cap native-flux=5
   ```

5. **Reutiliza medios locales** copiándolos bajo el proyecto nativo y declarándolos en el
   `asset_manifest`; no referencies rutas fuera del proyecto.
6. **Conduce las etapas** con `next`/`submit`. En `compose`, renderiza, ejecuta `montage inspect` y
   envía la revisión antes de publicar con `{"local_export": true}`. La guía completa está en
   [flow.md](flow.md).
7. **Valida** con `montage backlot NUEVO` y `framecraft cost NUEVO`; la inspección técnica ya se
   hizo en `compose`.

El proyecto legado y el nativo tienen ledgers distintos. El gasto comprometido del antiguo no se
transfiere; queda en su `.billing` y se consulta con `cost` sobre el ID antiguo.

## 5. Cerrar el dinero antes de archivar

```bash
framecraft cost ID
framecraft cancel ID CLAVE
framecraft reconcile ID CLAVE --confirmed 1.25
framecraft reconcile ID CLAVE --rejected
```

Toma la `key` completa del informe. Un trabajo `uncertain` o `failed-unknown` retiene el importe y
no se reenvía. No borres `projects/.billing` hasta que el informe esté conciliado: es el único
registro de reservas, cobros y política.

## 6. Respaldo de `FRAMECRAFT_HOME`

Qué conservar y qué se puede reconstruir:

| Ruta | ¿Respaldo? | Motivo |
| --- | --- | --- |
| `config.json`, `channels/` | Sí | Preferencias y canales. |
| `projects/` | Sí | Manifiestos, checkpoints, artefactos, renders y plan. |
| `projects/.billing/*.sqlite3` | Sí | Ledger, política y recibos por alcance. |
| `references/` | Sí | Perfiles medidos y lecturas. |
| `installed-files.json` | Sí | Propiedad de los archivos que el instalador puede reemplazar. |
| `versions/`, `venvs/` | No | Se reinstalan; contienen rutas absolutas. |
| `upstream/`, `openmontage-runtime.json` | No | El instalador crea el checkout fijado y su marcador. |
| `creative/`, `hyperframes/`, `whisper/` | No | Se reinstalan desde sus locks. |
| `bin/framecraft` | No | El instalador lo regenera con la ruta de `FRAMECRAFT_HOME`. |
| Claves `FAL_KEY`, `ELEVENLABS_API_KEY` | No | Viven en el entorno, no en el HOME. |

Con las producciones detenidas:

```bash
export FRAMECRAFT_HOME="${FRAMECRAFT_HOME:-$HOME/.framecraft}"
export BACKUP=/ruta/fuera/del/repositorio
mkdir -p "$BACKUP"
paths=(config.json projects)
for name in installed-files.json channels references; do
  [ -e "$FRAMECRAFT_HOME/$name" ] && paths+=("$name")
done
tar -C "$FRAMECRAFT_HOME" -czf "$BACKUP/framecraft-state-$(date +%F).tar.gz" "${paths[@]}"
chmod 600 "$BACKUP"/framecraft-state-*.tar.gz
```

Si `config.json` cambia la clave `projects`, respalda esa ruta y su `.billing` por separado; el
bloque anterior asume la disposición por defecto.

Si no puedes detener el proceso, copia cada SQLite con su propia copia consistente:

```bash
sqlite3 "$FRAMECRAFT_HOME/projects/.billing/project-ID.sqlite3" \
  ".backup '$BACKUP/project-ID.sqlite3'"
```

Sin `sqlite3`, detén sesiones y comandos antes de copiar el archivo. Un `.billing` copiado a mitad
de una transacción puede quedar ilegible.

### Restaurar

```bash
export FRAMECRAFT_HOME=/ruta/nueva/.framecraft
mkdir -p "$FRAMECRAFT_HOME"
tar -C "$FRAMECRAFT_HOME" -xzf /ruta/fuera/framecraft-state-2026-11-29.tar.gz
chmod 700 "$FRAMECRAFT_HOME"
uv run --locked install.py
"$FRAMECRAFT_HOME/bin/framecraft" doctor
"$FRAMECRAFT_HOME/bin/framecraft" montage doctor
"$FRAMECRAFT_HOME/bin/framecraft" cost ID
```

El lanzador nuevo codifica esta ruta; no uses el `framecraft` anterior del `PATH`. Si no
restauraste `installed-files.json`, instala con `--agents none` o retira las copias de skill
antiguas para evitar «Archivo preexistente ajeno a Frame Craft». El instalador crea las versiones,
entornos, checkout nativo y lanzador para esa máquina. No copies
`venvs/`, `upstream/` ni binarios entre sistemas operativos distintos: las rutas y los executables
no son portables. Restaura siempre `projects/` y `.billing/` juntos, con los mismos nombres de
archivo; el `scope` del manifiesto apunta al nombre del ledger.

Si restauras un `.billing` por separado, déjalo en `projects/.billing/` con el mismo nombre y
verifica con `framecraft cost ID`. Después prueba una producción de cada ruta con `status` y
`montage next`.

## 7. Actualizar sin perder proyectos

```bash
uv run --locked install.py
```

El instalador copia una versión nueva bajo `versions/`, prepara su entorno y apunta el lanzador a
ella. Los proyectos, canales, referencias y ledgers no se mueven. Los comandos legados siguen
disponibles en la versión nueva. `--legacy-only` instala solo la ruta anterior y omite OpenMontage;
no lo uses si quieres producir en nativo.

## 8. Errores típicos

| Síntoma | Causa y salida |
| --- | --- |
| «Este proyecto conserva su formato legado» | Usa los comandos legados o recrea con un ID nuevo. |
| `cost` muestra cero tras restaurar | Falta `projects/.billing` o el archivo se renombró. |
| `montage doctor` falla tras copiar `openmontage-runtime.json` | El marcador apunta a un checkout que no existe; reinstala. |
| `run` reconstruye una producción ya entregada | Usa `resume` para continuar sin rehacer. |
| `montage start` rechaza el ID | El directorio ya existe; elige otro ID. |
| El lanzador apunta a una ruta antigua | Reinstala con el `FRAMECRAFT_HOME` nuevo y usa `$FRAMECRAFT_HOME/bin/framecraft`. |
| «Archivo preexistente ajeno a Frame Craft» | Restaura `installed-files.json` o instala con `--agents none`. |

## 9. Checklist de migración

- [ ] `montage next ID` confirma que el proyecto es legado.
- [ ] `cost ID` conciliado, sin trabajos inciertos.
- [ ] Proyecto, `.billing` e `installed-files.json` respaldados.
- [ ] Fuentes copiadas fuera del proyecto nuevo.
- [ ] ID nuevo abierto y autorizado.
- [ ] Medios copiados bajo el proyecto nativo y declarados.
- [ ] `montage next` y Backlot muestran el avance.
- [ ] Proyecto legado conservado de solo lectura.
