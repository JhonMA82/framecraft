# Auditoría correctiva

> **Snapshot histórico.** Revisión hecha contra `f293764` antes de la integración. La entrega
> verificada es `7089c17`; consulta el [informe de entrega](../delivery-report.md) para el
> estado verificado.

El HEAD de `JhonMA82/framecraft` se consultó antes de modificar el checkout. Correspondía a `f293764e35597e15f2ec7752a26a89fe29df344a`. La versión anterior se apoyaba en `framecraft/pipeline.py` para decidir y ejecutar etapas. El uso de HyperFrames se limitaba principalmente a la composición generada por FFmpeg y archivos HTML sencillos.

OpenMontage estaba en `2e003e65fa99a0f329478a2c1cdcf26bc481933a`. Se revisaron `AGENT_GUIDE.md`, los manifiestos dinámicos en `pipeline_defs`, las restricciones de `lib/checkpoint.py`, el registro de herramientas, `tools/video/video_compose.py`, los contratos fal y la composición de estado de Backlot. OpenMontage no ejecuta un runtime de agentes propio. Su contrato es declarativo y el anfitrión sigue las skills de la etapa. Las aprobaciones de pipeline eran un requisito verificable en los checkpoints, incluidos los prerequisitos al avanzar.

La adaptación conserva el rechazo original de hitos sin permiso. Introduce una delegación separada, validada contra el ledger, y adapta la presentación de Backlot para identificar ese estado. Los parches se aplican localmente al commit y preservan la licencia AGPL. El composer de Remotion mantiene su dependencias fijadas y su licencia de uso personal. La CLI de HyperFrames se resuelve desde el paquete instalado; se preserva su contrato de instalación y validación del Registry.

La [matriz](upstream-integration-matrix.md) enumera los archivos exactos de cada recurso. Se distingue el uso de herramientas y componentes en ejecuciones nativas del descubrimiento de recursos de autoría. Los servicios externos de bibliotecas, enlaces y conectores conservan sus términos y deberán pasar por un contrato presupuestal antes de ejecutar cualquier herramienta comercial.

Las distribuciones externas se obtienen por commit y se conservan con licencias y avisos. Los repositorios contienen material enlazado con su propia procedencia. El instalador realiza el checkout local, sin publicar un fork ni copiar bibliotecas restringidas al repositorio Frame Craft.
