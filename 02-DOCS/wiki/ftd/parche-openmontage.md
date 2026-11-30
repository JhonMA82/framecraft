---
author: Juan José
branch: main
status: in-progress
---
# Verificación del parche de OpenMontage

## Intent

Cerrar el hueco detectado en la revisión: `montage.location()` solo comprobaba el commit del
marcador. Un checkout en el commit fijado con el parche revertido pasaba el doctor y desactivaba la
aprobación delegada sin aviso. Hay que verificar en cada ejecución que los archivos que toca el
parche siguen intactos.

## Scope

Dentro: `integrations/openmontage/install_runtime.py` (registrar hashes), `framecraft/montage.py`
(verificar al resolver el checkout), tests de integridad, y las dos frases de documentación que
describen el doctor.

Fuera: modificar el parche o OpenMontage, firmar el marcador, y cambiar el comportamiento del
override explícito `FRAMECRAFT_OPENMONTAGE`.

## Checklist

- [x] El instalador guarda en el marcador los hashes de los archivos que toca el parche — prueba: marcador con `patched`.
- [x] `location()` rechaza un archivo del parche ausente o alterado — prueba: test unitario.
- [x] Un marcador antiguo sin hashes se verifica con `git apply --reverse --check` o pide reinstalar — prueba: revisión de código.
- [x] La documentación del doctor describe la verificación — prueba: `docs/flow.md` y `docs/reference.md`.
- [x] Suite del módulo verde y enlaces sin romper — prueba: comandos ejecutados.

## Evidence

- `install_runtime.patched_files` registra los 5 archivos del parche: `backlot/state.py`,
  `backlot/ui/board.js`, `lib/checkpoint.py`, `tools/video/hyperframes_compose.py` y
  `tools/video/video_compose.py`.
- `_verify_patch` comprueba los hashes en cada `location()` gestionado; un marcador antiguo sin
  `patched` cae a `git apply --reverse --check` o pide reinstalar.
- Tests: `uv run --locked python -m unittest discover -s tests -p 'test_native_montage.py' -v`
  → 10 pruebas, 4 nuevas OK, 6 integraciones nativas omitidas por falta de instalación.
- Suite completa: 32 pruebas; 9 fallos/errores en `EndToEnd` por ausencia del filtro `flite` en
  este FFmpeg (`ffmpeg -filters | grep -c flite` → 0). Es una limitación del entorno, no de este
  cambio; la suite que ejercita el módulo pasa.
- Enlaces: 17 archivos Markdown, 0 problemas. `git diff --check`: exit 0.
- `rsc risk` acotado a los archivos del cambio: tier 1, un revisor.
- Revisión independiente (PatchReview): 2 hallazgos, ambos aplicados.
  - Un checkout canónico sin marcador ya no se devuelve sin verificar: se comprueba con el parche
    o se rechaza. Test `test_canonical_checkout_without_marker_is_not_trusted`.
  - El marcador debe cubrir los cinco destinos (`PATCHED`); un mapa parcial se rechaza. Test
    `test_marker_requires_all_patch_targets`.
  - Añadida la comprobación de deriva con `patch_sha256`; test
    `test_marker_patch_hash_mismatch_is_rejected`.
- Tests del módulo finales: 13 pruebas, 7 nuevas OK, 6 integraciones nativas omitidas.
- Publicación: commit `b96aa06` en `origin/main` (`51d202f..b96aa06`), 5 archivos, +127/−9.

## Next

Publicado en `origin/main` como `b96aa06`. No quedan pasos pendientes.
