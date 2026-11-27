# Frame Craft

Para producciones nuevas usa Frame Craft Director → OpenMontage. El fork de trabajo instala un commit fijado con el parche en `integrations/openmontage/`. El usuario conserva sus canales, preferencias, proyectos y ledger existentes.

- `framecraft/montage.py` coordina la CLI y su autorización.
- `framecraft/montage_worker.py` usa el entorno independiente de OpenMontage, sus esquemas, sus checkpoints, Backlot y los renderizadores.
- `ledger.py` y `providers.py` conservan la reserva transaccional, prevención de duplicados y conciliación. Nunca pases claves a las herramientas nativas de OpenMontage por fuera del broker.
- `pipeline.py` y las entradas CLI anteriores permiten recuperar proyectos legados.
- `skills/framecraft-director` es la única skill visible. Recursos y contratos especializados se descubren en `montage next`.
- `examples/native_showcase.py` compone y renderiza muestras locales mediante los pipelines nativos. No incluye claves ni gasta créditos.

Usa `uv run --locked python -m unittest discover -s tests -v`. Los tests nativos requieren la instalación con OpenMontage. Para presupuestos usa transportes simulados. Conserva licencias y procede conforme a las [decisiones](docs/architecture/decisions.md).
