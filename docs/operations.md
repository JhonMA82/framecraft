# Operación

Para el recorrido completo, desde la instalación hasta la conciliación de una reserva, consulta el
[flujo](flow.md). Para banderas, claves y variables, la [referencia](reference.md).

## Instalación y preferencias

Ejecuta `uv run --locked install.py` con Python/uv, Git, Node 22+ y FFmpeg compatible disponibles.
Las herramientas de producción, la skill principal y las bibliotecas instaladas viven bajo
`FRAMECRAFT_HOME`. La ruta de los proyectos, sus checkpoints y sus preferencias se conserva. El
ejecutable se apunta a la versión nueva después de preparar dependencias. La reinstalación usa sus
locks y no limpia el entorno activo.

El instalador acepta `--agents all|omp|codex|claude|opencode|none`, `--project-local DIR`,
`--hyperframes`, `--whisper` y `--legacy-only`. Sin `--legacy-only` aprovisiona OpenMontage,
HyperFrames, Remotion y Faster Whisper. Con `opencode`, la skill se instala en
`~/.config/opencode/skills/` y el comando `/framecraft-director` en `~/.config/opencode/commands/`.

`framecraft config --file AJUSTES.json` y `framecraft channel MI-CANAL --file CANAL.json`
configuran idioma, tamaño, FPS, voz, proveedores, método de subtítulos, identidad y reglas
editoriales. `framecraft config` muestra la configuración efectiva. `framecraft styles` lista los
estilos y sus slugs.

Dos claves no gobiernan la producción nativa: `budget_usd` y `renderer`. El presupuesto se fija con
`montage authorize` y el renderer lo elige el estilo, salvo `--renderer` al abrir la producción.

## Producción y seguimiento

El agente llama a los comandos y prepara los archivos intermedios. En el uso normal el usuario
entrega la intención, concede el alcance de gasto y aprueba cuando el modo lo exige.

| Acción | Comando |
| --- | --- |
| Abrir proyecto | `montage start ID "intención" --channel CANAL` |
| Recuperar trabajo | `montage next ID` |
| Enviar el artefacto de la etapa | `montage submit ID ARCHIVO` |
| Aprobar una propuesta interactiva | `montage approve ID` |
| Autorizar gasto | `montage authorize ID --usd TOTAL --cap MODELO=TOPE` |
| Crear recursos comerciales | `montage generate ID ARCHIVO` |
| Consultar storyboard y estado | `montage backlot ID` o `montage state ID` |
| Obtener un bloque oficial | `montage registry ID BLOQUE` |
| Diagnosticar recursos creativos | `montage creative-doctor` |
| Registrar aplicación de conocimiento | `montage creative-use ID ARCHIVO.json` |
| Renderizar y validar | `montage render ID` y `montage inspect ID` |
| Revisar una composición | `montage studio ID` |
| Recuperar una etapa para corregirla | `montage invalidate ID ETAPA` |
| Crear lote desde intenciones | `montage batch ARCHIVO --channel CANAL` |

Prefija cada comando con `framecraft`. `submit` recibe un mapa de artefactos con `version: "1.0"`
y el esquema que devuelve `montage next`. `invalidate` exige que la autorización permita regenerar.
`studio` abre Remotion Studio o el preview de HyperFrames según el renderer; no edita los artefactos
canónicos, que son JSON bajo el proyecto.

El lote crea de 1 a 25 proyectos con un mismo canal y un ledger compartido. Autoriza una vez desde
el ID devuelto como `authorize_from`; el límite acumulado se aplica a todas las solicitudes. No
reautorices a mitad del lote: invalida los recibos en vuelo. El formato del archivo y el detalle
están en el [flujo](flow.md#7-lote).

La exportación aprobada está en `renders/final.mp4`. El paso de salida local comprueba el hash
aprobado y genera `production-manifest.json`, portada, guion, descripción, storyboard, fuentes,
procedencia, coste, calidad y SRT cuando corresponda. Un proyecto no completa este paso si falta el
paquete. Usa Backlot para monitorear. Si se interrumpe una ejecución, `montage next` lee los
checkpoints reales de OpenMontage y preserva el ledger. El render puede repetirse con el mismo
montaje y recursos.

## Autorización, autonomía y dinero

`--autonomy` decide quién aprueba. El valor por defecto es `automatic`: el recibo delegado acredita
el permiso inicial. `assisted` se detiene en `idea` y `proposal`; `director` respeta las compuertas
del pipeline. El usuario concede el alcance; el agente registra la autorización. Un proyecto
enteramente local se autoriza con `--usd 0`.

Consulta y cierra el dinero con:

- `framecraft cost ID`: informe del ledger, incluido el estado de cada trabajo.
- `framecraft cancel ID CLAVE`: cancela un trabajo `queued` con URL de cancelación.
- `framecraft reconcile ID CLAVE --confirmed USD` o `--rejected`: cierra una reserva incierta.

Toma la `key` completa del trabajo desde `framecraft cost ID`. Un envío `uncertain` o
`failed-unknown` retiene el importe y no se reenvía hasta conciliar.

## Referencias

`montage reference PERFIL VIDEO` calcula hoja de contactos, métricas de cortes, apariencia y eventos
audiovisuales; requiere HyperFrames. El agente revisa la evidencia y llama a
`montage reference PERFIL --observations ARCHIVO` para registrar su análisis cualitativo.
`montage start ... --reference PERFIL` conserva esa lectura y la paleta sugerida. El director
adapta el storyboard y el ritmo sin copiar el medio fuente.

## Errores frecuentes

- Si falta Chrome, ejecuta el instalador completo. Si falla el renderer, consulta el diagnóstico
  antes de cambiarlo.
- Si se agotó el presupuesto o el modelo queda fuera del tope, revisa `framecraft cost ID`. Autoriza
  un alcance nuevo explícitamente si procede.
- Si falta el ID remoto tras un envío incierto, conserva la reserva y concilia con el proveedor
  antes de reintentar.
- Si un proyecto es anterior a esta integración, usa `framecraft status ID` y `framecraft resume ID`
  con el formato del [pipeline legado](legacy-plan.md); la [guía de migración](migration.md) cubre
  la transición, la reutilización en nativo y el respaldo. Los proyectos nuevos del Director usan
  `montage`.
- Si CUDA falla o no hay GPU, verifica la ejecución CPU de Whisper y FFmpeg antes de activar NVENC.
  Esta entrega no valida los controladores de una RTX 4070 SUPER.
