---
author: Juan José
branch: main
status: in-progress
---
# Regresión del recibo de lote

## Intent

Fijar con una prueba el comportamiento que la auditoría verificó a mano: la política es única por
lote, reautorizar cambia la huella e invalida los recibos en vuelo, y el importe ya comprometido no
se puede recortar. Sin prueba, una refactorización del ledger o del recibo podría romperlo en
silencio.

## Scope

Dentro: una prueba unitaria en `tests/test_framecraft.py` que usa el ledger real y
`montage_worker.verify_receipt`, sin instalar OpenMontage.

Fuera: cambiar el producto, el formato del recibo o la política del lote.

## Checklist

- [x] Documento FTD creado.
- [x] La prueba demuestra que reautorizar invalida el recibo anterior — prueba: la llamada lanza «cambió».
- [x] La prueba demuestra que el compromiso sobrevive y que no se puede rebajar el presupuesto por debajo — prueba: `reserved` y error «inferior».
- [x] La prueba demuestra que el recibo nuevo sí pasa — prueba: `verify_receipt` devuelve la política.
- [x] Verificación y riesgo registrados.

## Evidence

- Prueba añadida en `tests/test_framecraft.py`, clase `BatchReceipt`.
- `uv run --locked python -m unittest discover -s tests -p 'test_framecraft.py' -k BatchReceipt -v`
  → 1 prueba, OK en 0,010 s.
- `rsc risk tests/test_framecraft.py`: tier 1, un revisor.
- Enlaces: 17 archivos Markdown, 0 problemas. `git diff --check`: exit 0.
- Revisión independiente (ReceiptTestReview): 1 bloqueante, 2 should-fix y 3 nits; todos aplicados.
  - La reautorización mantiene la vigencia para que solo la huella pueda rechazar.
  - El recibo se emite con `montage.receipt`, no a mano.
  - Se añade política vencida, gasto ya entregado, límite de igualdad y las guardas de alcance,
    proyecto, etapa, pipeline y renderer.
- Mutantes comprobados en una copia temporal: base exit 0; `digest`, `window`, `scope`, `project`,
  `stage`, `pipeline`, `renderer`, `equality`, `committed` y `emitter` exit 1. Los diez matan la
  prueba.

- Publicación: commit `7362ceb` en `origin/main` (`b96aa06..7362ceb`), 1 archivo, +67/−2.

## Next

Publicado en `origin/main` como `7362ceb`. No quedan pasos pendientes.
