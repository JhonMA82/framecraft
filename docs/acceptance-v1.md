# Matriz de aceptación de Frame Craft 1.0 — snapshot histórico

> **Documento histórico, no estado actual.** Fotografía del parche contra `ab5184b`, tomada el
> 2026-11-27 antes de integrarse en `main`. La entrega verificada es `7089c17`. La tabla siguiente no se
> reevaluó: conserva los estados de aquel intento. Para el estado verificado del checkout, consulta
> el [informe de entrega](delivery-report.md) y `evidence/`.

Base objetivo del parche: `ab5184be16c0a22303bc252990caa818b2e20e54`.

**No es una declaración de cierre del producto.** En el momento de este informe, los módulos
nuevos se ejecutaron aisladamente en Linux, con Python 3.13 y FFmpeg 7.1.5. No fue posible clonar
el repositorio ni instalar los upstream en el entorno de autoría. La creación de una rama por el
conector de GitHub fue rechazada con HTTP 403. En ese momento el parche no se había aplicado ni
publicado en `main`; sí está integrado en `main`.

| ID | Requisito | Prioridad | Estado | Evidencia / limitación |
|---|---|---|---|---|
| FC-01 | OpenMontage y pipelines nativos | Crítica | BLOCKED_EXTERNAL | Adaptador existente preservado; ejecución integrada no repetida. |
| FC-02 | Backlot y Studios | Crítica | BLOCKED_EXTERNAL | Código previo preservado; requiere instalación. |
| FC-03 | HyperFrames y Registry | Crítica | BLOCKED_EXTERNAL | Calidad high para entrega; ejecución no repetida. |
| FC-04 | Remotion | Crítica | BLOCKED_EXTERNAL | Motor existente preservado; no instalado aquí. |
| FC-05 | Resolución creativa y detección de ausencias | Alta | PASS | Pruebas aisladas con repositorio Git real; el catálogo completo fijado requiere instalación. |
| FC-06 | Trazabilidad de declaraciones y ejecuciones | Alta | PASS | Pruebas de `native_creative`; integración del CLI pendiente de suite nativa. |
| FC-07 | Aplicación creativa y 14 estilos diferenciados | Crítica | FAIL | Selección y prueba parametrizada añadidas; no demuestra la aplicación por un agente ni los 14 resultados. |
| FC-08 | Validación de audio/vídeo y subtítulos | Crítica | PASS | FFmpeg real, MP4 válido y defectuoso, SRT inválido y alteración posterior. PASS se limita al módulo aislado. |
| FC-09 | Vinculación de revisión a fotogramas y hash | Crítica | PASS | Extracción real, prueba de alteración y verificación de hashes. PASS aislado. |
| FC-10 | Empaquetado local y manifiesto | Crítica | PASS | Prueba de empaquetado con medios reales y verificación de hashes. PASS aislado. |
| FC-11 | Integración de controles y exportación en checkpoints | Crítica | BLOCKED_EXTERNAL | Cambios en worker y test nativo añadido, todavía no ejecutado contra upstream. |
| FC-12 | Presupuesto, autonomía, recuperación, regeneración | Crítica | BLOCKED_EXTERNAL | Broker y ledger preservados; suite completa pendiente de instalación. |
| FC-13 | Política persistente nativa para canales | Alta | FAIL | No implementada en este parche. |
| FC-14 | Proveedores y catálogo de modelos | Crítica | BLOCKED_EXTERNAL | Adaptadores existentes preservados, no se validaron todos los contratos. |
| FC-15 | Transcripción local y CUDA/NVENC | Alta | READY_FOR_USER_VALIDATION | Para hardware objetivo y APIs reales, tras validar la instalación; transcripción completa no ejecutada aquí. |
| FC-16 | Análisis avanzado de referencias y generalización | Crítica | FAIL | No se completó evidencia de generalización ni nuevos renders de referencia. |
| FC-17 | Instalación y actualización | Crítica | BLOCKED_EXTERNAL | Rutas creativas versionadas; reinstalación completa no ejecutada. |
| FC-18 | Documentación de cambios | Alta | PASS | Contrato, instrucciones y estado explícitos; auditoría total del repositorio no ejecutada. |
| FC-19 | Suite estricta | Alta | BLOCKED_EXTERNAL | Script añadido; requiere instalación y aplicación del parche. |
| FC-20 | OMP, Codex y Claude Code de intención a entrega | Crítica | BLOCKED_EXTERNAL | No hay sesión de runtime disponible. |
| FC-21 | Evidencias audiovisuales completas y 1080×1920 | Crítica | FAIL | Se probaron fixtures técnicos pequeños; no se regeneraron las ocho producciones. |
| FC-22 | Pruebas de proveedores reales | Alta | READY_FOR_USER_VALIDATION | Responsabilidad del propietario; no se hicieron solicitudes comerciales. |

Los PASS de módulos aislados no significan aceptación integrada. Los FAIL no se delegan al usuario como pruebas de credenciales: son requisitos de ingeniería aún sin cierre. Para revalidar, aplica el parche al checkout fijado, instala las dependencias y ejecuta `scripts/acceptance.py`.
