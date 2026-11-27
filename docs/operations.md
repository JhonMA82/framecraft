# Operación

## Instalación y preferencias

Ejecuta `uv run --locked install.py` con Python/uv, Git, Node 22+ y FFmpeg compatible disponibles. Las herramientas de producción, la skill principal y las bibliotecas instaladas viven bajo `FRAMECRAFT_HOME`. La ruta original de los proyectos, sus checkpoints y sus preferencias se conserva. El ejecutable se cambia después de preparar dependencias. La reinstalación usa sus locks y no limpia el entorno activo.

`framecraft config --file AJUSTES.json` y `framecraft channel MI-CANAL --file CANAL.json` configuran idioma, tamaño, FPS, voz, presupuesto, proveedores, método de subtítulos, identidad y reglas editoriales. Consulta `framecraft config` para ver opciones reconocidas. El estilo elige un pipeline preferido y una estrategia de render.

## Producción y seguimiento

El agente llama a los siguientes comandos y prepara los archivos intermedios. En el uso normal el usuario entrega la intención y el alcance de gasto.

| Acción | Comando |
| --- | --- |
| Abrir proyecto | `montage start ID "intención" --channel CANAL` |
| Recuperar trabajo | `montage next ID` |
| Autorizar proyecto | `montage authorize ID --usd TOTAL --cap MODELO=TOPE` |
| Aprobar una propuesta interactiva | `montage approve ID` |
| Consultar storyboard y estado | `montage backlot ID` o `montage state ID` |
| Obtener un bloque oficial | `montage registry ID BLOQUE` |
| Diagnosticar recursos creativos | `montage creative-doctor` |
| Registrar aplicación de conocimiento | `montage creative-use ID ARCHIVO.json` |
| Crear recursos | `montage generate ID ARCHIVO` |
| Renderizar y validar | `montage render ID` y `montage inspect ID` |
| Revisar una composición | `montage studio ID` |
| Recuperar una etapa para corregirla | `montage invalidate ID ETAPA` |
| Crear lote desde intenciones | `montage batch ARCHIVO --channel CANAL` |

Prefija cada comando con `framecraft`. El lote crea proyectos con un mismo canal y ledger compartido. Autoriza una vez desde el ID devuelto como `authorize_from`. El límite acumulado se aplica a todas sus solicitudes. El agente no repite los gastos ya reservados para el mismo recurso de un proyecto.

La exportación aprobada está en `renders/final.mp4`. El paso de salida local comprueba el hash aprobado y genera `production-manifest.json`, portada, guion, descripción, storyboard, fuentes, procedencia, coste, calidad y SRT cuando corresponda. Un proyecto no completa este paso si falta el paquete. Usa Backlot para monitorear. Los Studios permiten inspeccionar y editar los artefactos dentro del proyecto. Los artefactos no se exponen como un editor web propio. Si se interrumpe una ejecución, `montage next` lee los checkpoints reales de OpenMontage y preserva el ledger. La renderización puede repetirse con el mismo montaje y recursos.

## Referencias

`montage reference PERFIL VIDEO` calcula hoja de contactos, métricas de cortes, apariencia y eventos audiovisuales. El agente revisa la evidencia y llama a `montage reference PERFIL --observations ARCHIVO` para registrar su análisis cualitativo. `montage start ... --reference PERFIL` conserva esa lectura y la paleta sugerida. El director adapta el storyboard y el ritmo sin copiar el medio fuente.

## Errores frecuentes

- Si falta Chrome, ejecuta el instalador completo. Si falla el renderer, consulta el diagnóstico antes de cambiarlo.
- Si se agotó el presupuesto o el modelo queda fuera del tope, revisa `framecraft cost ID`. Autoriza un alcance nuevo explícitamente si procede.
- Si falta el ID remoto tras un envío incierto, conserva la reserva hasta que puedas conciliar con el proveedor.
- Si un proyecto es anterior a esta integración utiliza `framecraft status ID` y `framecraft resume ID` en el formato anterior. Los nuevos proyectos del Director usan `montage`.
- Si CUDA falla o no hay GPU, verifica la ejecución CPU de Whisper y FFmpeg antes de activar NVENC. Esta entrega no valida los controladores de una RTX 4070 SUPER.
