---
author: Juan José
branch: main
status: in-progress
---
# Guía de migración y respaldo

## Intent

Cerrar el último hueco de la auditoría: un operador con proyectos anteriores no tiene un
procedimiento para saber qué tiene, seguir produciéndolo, reutilizarlo en la ruta nativa o
respaldar su estado sin perder el ledger. La guía debe separar lo que se conserva de lo que se
reinstala.

## Scope

Dentro: `docs/migration.md` (nuevo), enlaces en `README.md`, `docs/operations.md`,
`docs/reference.md`, `docs/legacy-plan.md` y `docs/flow.md`.

Fuera: código, conversión automática de proyectos, cambios al formato del manifiesto.

## Checklist

- [x] Documento FTD creado.
- [x] La guía distingue proyecto legado y nativo con un comando verificable — prueba: `montage next` y manifiesto.
- [x] La guía cubre seguir el legado, recrear en nativo, cerrar el dinero y archivar.
- [x] La guía cubre respaldo/restauración de `FRAMECRAFT_HOME` y qué no se copia.
- [x] Enlaces y afirmaciones verificados — prueba: chequeo de enlaces.

## Evidence

- `docs/migration.md` creado con detección, tres rutas de decisión, ciclo legado, recreación nativa,
  conciliación, respaldo/restauración y actualización.
- Enlazado desde `README.md`, `docs/operations.md`, `docs/reference.md`, `docs/legacy-plan.md` y
  `docs/flow.md`.
- Enlaces: 18 archivos Markdown, 0 problemas. `git diff --check`: exit 0.
- Comandos de respaldo probados en un HOME temporal: el `tar` restaura `config.json` y
  `projects/.billing/project-ID.sqlite3` sin exigir `channels/` ni `references/`.
- Revisión independiente (MigrationReview): 8 hallazgos, todos aplicados.
  - Nombres de modelo legados (`flux`, `voice-fal`) y tope de voz.
  - Backlot lista los legados sin tablero de checkpoints.
  - `installed-files.json` en el respaldo y aviso de «Archivo preexistente ajeno».
  - Restauración invoca `$FRAMECRAFT_HOME/bin/framecraft`.
  - Hash de aprobación distinto en `assisted` y `director`.
  - Estados separados de checkpoints.
  - `montage inspect` antes de publicar, no después.
  - Ruta `projects` configurable advertida.

- Publicación: commit `3c15757` en `origin/main` (`7362ceb..3c15757`), 6 archivos, +240/−4.

## Next

Publicada en `origin/main` como `3c15757`. No quedan pasos pendientes.
