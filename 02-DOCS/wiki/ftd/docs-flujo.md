---
author: Juan José
branch: main
status: in-progress
---
# Documentación del flujo completo y estados fechados

## Intent

Cerrar los huecos detectados en la auditoría: no existe una página que recorra el flujo
completo para una persona, faltan referencia de comandos/configuración/entorno, y dos
documentos de estado (`acceptance-v1.md`, `delivery-report.md`) contradicen el repositorio
actual. El objetivo es que alguien pueda instalar, producir, autorizar gasto, recuperar una
reserva incierta y actualizar sin leer el código.

## Scope

Dentro: `README.md`, `docs/flow.md` (nuevo), `docs/reference.md` (nuevo),
`docs/operations.md`, `docs/acceptance-v1.md`, `docs/delivery-report.md`,
`docs/creative-library.md`, `docs/legacy-plan.md` (nuevo, movido desde la skill),
`docs/architecture/upstream-audit.md`.

Fuera: código de `framecraft/`, tests, parches de upstream, `.rsc.json` y la wiki de
conocimiento fuera de este documento.

## Checklist

- [x] Documento FTD creado — prueba: este archivo existe con las secciones exigidas.
- [x] `docs/flow.md` recorre instalación → alta → autorización → etapas → assets → composición → revisión → entrega → lote → conciliación → actualización.
- [x] `docs/reference.md` lista comandos, banderas, claves de configuración, variables de entorno, rutas y contrato de salida.
- [x] `docs/acceptance-v1.md` queda fechado como snapshot histórico y no se lee como estado actual.
- [x] `docs/delivery-report.md` solo afirma lo verificable en este checkout (commits, tests, evidencia incluida).
- [x] `README.md` y `docs/operations.md` enlazan las páginas nuevas, incluyen `submit` y el camino de conciliación, y corrigen la frase sobre Studios.
- [x] `docs/creative-library.md` mapea cada estilo a su slug y a su pipeline/renderer.
- [x] `docs/legacy-plan.md` conserva el contrato del pipeline legado y `skills/framecraft-director/references/production.md` deja de existir.
- [x] Verificación: todos los enlaces relativos resuelven y no quedan las afirmaciones retiradas (`corrective/openmontage`, ZIP de evidencia, ocho muestras incluidas).

## Evidence

- `docs/flow.md`: recorre instalación, alta, autorización, etapas, assets, composición, revisión,
  entrega, lote, conciliación, seguimiento y actualización. Enlazado desde `README.md` y
  `docs/operations.md`.
- `docs/reference.md`: comandos contrastados con `framecraft/cli.py` y `framecraft/montage.py`;
  configuración con `core.DEFAULT` y `validate_config`; rutas con `core.HOME`, `scope_path` e
  `install_runtime.py`.
- Verificación de enlaces: 17 archivos Markdown, 0 enlaces o anclas rotas.
- Verificación de comandos: 0 tokens `framecraft …` o `montage …` desconocidos frente al parser.
- `git diff --check`: sin errores (exit 0).
- Afirmaciones retiradas: 0 `corrective/openmontage`, 0 «ZIP de evidencia»; `1080×1920` solo
  aparece en la matriz histórica y en la negación del informe de entrega.
- `skills/framecraft-director/references/production.md` retirado; `docs/legacy-plan.md` presente.
- `rsc risk README.md docs skills`: tier 1, un revisor. El tier 2 del árbol completo proviene de
  archivos no versionados del arnés (`.rsc.json`, `.omp/hooks`, `01-TOOLS/_TEMPLATE/.env.example`),
  ajenos a este cambio.
- Revisión independiente (DocsReview): 5 hallazgos, todos aplicados.
  - `compose` exige `review_candidate_sha256` y `final_review` con `output_path`; documentado en
    `flow.md` y `reference.md`.
  - El doctor nativo no verifica el parche; la afirmación se corrigió.
  - El recibo de etapa solo aplica con etapa activa; corregido en `flow.md` y `reference.md`.
  - Límite de ID corregido de 63 a 64.
  - `--renderer` solo sustituye el renderer, no el pipeline; corregido en `creative-library.md`.
- Publicación: commit `51d202f` en `origin/main` (`7089c17..51d202f`), 9 archivos, +630/−86.

## Next

Publicado en `origin/main` como `51d202f`. No quedan pasos pendientes.
