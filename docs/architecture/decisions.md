# Decisiones

## ADR-01 · Recuperar OpenMontage

Aceptada. OpenMontage ejecuta el pipeline declarativo, los checkpoints y la composición. Se fija el commit `2e003e65fa99a0f329478a2c1cdcf26bc481933a`. El protocolo previo de Frame Craft queda disponible para proyectos legados. Las nuevas producciones del Director usan el mismo espacio que Backlot. OpenMontage conserva sus etapas, manifiestos y esquemas originales.

## ADR-02 · Delegación verificable

Aceptada. El bloqueo de OpenMontage se adapta mediante recibo explícito ligado a etapa, alcance, vigencia y ledger. El worker verifica el ledger, y el parche permite una categoría de aprobación delegada distinta de la humana. Se mantiene la restricción de prerequisitos y se hace visible la delegación en Backlot. Se conservan aprobaciones interactivas en modos asistido y director.

## ADR-03 · Modelos y transacciones

Aceptada. SQLite sigue siendo la fuente de contabilidad y dura más que el proceso de un agente. Los adaptadores nativos FLUX.3 y Kling O3 proporcionan catálogo, selección y construcción de solicitudes. El mecanismo de pago separa construcción de la petición y envío, con reservas antes de enviar y polling sin duplicación. Los endpoints sin adaptación nativa conservan la ruta de compatibilidad por el broker. El uso externo de herramientas comerciales de OpenMontage queda fuera de la ruta admitida.

## ADR-04 · Render y licencia

Aceptada. HyperFrames y Remotion se instalan de manera reproducible. El registro de HyperFrames usa el CLI fijado. El composer React procede de OpenMontage y conserva su lock. Ambos dan lugar a composiciones editables. Se preparan FFmpeg y Faster Whisper para el procesamiento. Los recursos creativos externos se descargan al equipo del operador. No se copian sus árboles al repositorio público.
