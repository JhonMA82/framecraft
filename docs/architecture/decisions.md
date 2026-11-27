# Decisiones de arquitectura

## ADR-01 · Dirección en el agente y ejecución local

Aceptada. OMP, Codex y Claude Code conservan conversación, investigación, visión, razonamiento y guion. El contrato versionado y la skill alimentan un ejecutor Python sin dependencias en su núcleo. FFmpeg y HyperFrames son motores externos. SQLite conserva el compromiso de gasto de cada scope de autorización, y el sistema de archivos conserva insumos, historial y checkpoints. Renderizar de nuevo conserva los recursos de pago si el plan y sus dependencias coinciden.

OpenMontage tiene pipelines y un inspector útiles, pero su contrato de aprobación explícita al seleccionar renderizadores y cambiar estrategias entra en conflicto con la autonomía autorizada. La alternativa evita parchear ese comportamiento o cargar sus dependencias y duplicar el estado de proyecto. La auditoría documenta sus contratos y Backlot. En Frame Craft, la línea de tiempo editable es HTML/SVG por escena más manifiesto para la composición completa. HyperFrames Studio permite inspeccionar una escena localmente.

## ADR-02 · Tope, estado incierto y alcance

Aceptada. Una autorización es permanente hasta el vencimiento configurado para su alcance: proyecto, lote o política compartida. El operador puede rectificar un importe confirmado con evidencias del proveedor. El ledger toma reserva y comprueba la versión de autorización en una sola transacción. El frontend de usuario es un CLI local. Una vez escrita una reserva, ninguna ruta automática reenvía un POST con respuesta incierta. Se vuelve a consultar un ID conocido y se vuelve a descargar si hace falta.

El límite efectivo aplica a operaciones iniciadas por el harness según la tarifa consultada o tope manual explícito. La facturación real depende de precios y reglas del proveedor. Mantener expuesto el importe no conciliado preserva el margen. Si el proveedor carece de un contrato de precio razonablemente acotado, detenerse y ajustar catálogo/configuración. Los saldos de la cuenta y la facturación del agente anfitrión están fuera de este ledger.

## ADR-03 · Medios y calidad

Aceptada. H.264/AAC en MP4, píxel cuadrado, fps racional comprobado, PTS por cantidad entera de frames. La voz proporciona la escala de montaje. Cuando está instalado, Faster Whisper alinea por palabra. En modo escena, las entradas SRT se subdividen dentro de la ventana de narración medida y esa degradación queda registrada. La exportación requiere revisión técnica y creativa. Elegir NVENC mediante prueba efectiva al iniciar; CPU disponible con libx264.
