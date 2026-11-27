# Frame Craft

Python estándar organiza proyectos, aprobaciones, ejecución y exportación. Usa un solo contrato de plan. El agente anfitrión investiga, dirige y revisa. FFmpeg e HyperFrames renderizan. Los proveedores se invocan únicamente por `providers.py` tras una reserva persistida.

- `core.py` define validación y escritura atómica.
- `ledger.py` controla reservas en micro-USD con transacciones SQLite.
- `pipeline.py` contiene checkpoints y caché. El estado de proyecto y el ledger se deben poder retomar.
- `media.py` implementa composición y comprobaciones técnicas. Mantén los binarios sin secretos.
- `framecraft/data/` contiene catálogos versionados. Audita contratos oficiales antes de actualizar endpoints, payloads o unidades.
- `skills/framecraft-director` es el único punto de entrada por agente. No dupliques workflows por anfitrión.

Gestiona Python y dependencias con uv: `pyproject.toml` declara el paquete y `uv.lock` fija la resolución. Prueba con `uv run python -m unittest discover -s tests -v`. Usa recursos locales y dobles de transporte. Mantén las pruebas de pago separadas. No registres credenciales ni reenvíes solicitudes inciertas. Revisa documentación, efectos de concurrencia y cambios al esquema con cada actualización.
