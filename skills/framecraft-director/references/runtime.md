# Contrato de dirección

## Etapas y herramientas

Los pipelines y esquemas los proporciona la revisión instalada de OpenMontage. El resultado de `montage next` declara el contrato de la etapa. El archivo de entrada de `submit` es un mapa por nombre de artefacto. Sus valores son objetos con version 1.0. Usa la información de `schema_dir` y ejemplos de upstream. Guarda cada archivo de trabajo bajo el proyecto. Evita rellenar campos con datos inventados.

La autorización inicial se aplica exclusivamente al proyecto y su renderizador aprobado. Una operación comercial sólo es admisible durante assets y dentro de los topes por modelo. El renderer y FFmpeg reciben un entorno sin credenciales. No uses rutas de herramientas comerciales recomendadas por el Agent Guide o las skills si no pasan por el broker. Si está permitido el fallback en la política, sólo una denegación inequívoca del envío puede activar el siguiente modelo. Ante timeout incierto, reanuda con el mismo ID de recurso. La revisión de recursos pagados usa un entero `revision` permitido.

El contrato de `generate` acepta `slot`, `capability`, `prompt`, `text`, `seconds`, `aspect`, `image`, `audio`, `video` y `revision`. Las rutas de medios son relativas al proyecto y sólo se suben al proveedor bajo los permisos de la producción. `models` entrega el catálogo y los IDs de autorización. Las operaciones sin tarifa fiable deben resolverse con el operador.

## Composición

En HyperFrames usa timelines GSAP deterministas, clips con tiempos explícitos y componentes con bloqueo de versiones. Invoca `montage registry ID BLOQUE` para instalar desde el catálogo y `montage tool ID ARCHIVO` para `lint`, `validate`, `inspect` y `check`, con `{"name":"hyperframes_compose","operation":"check"}`. Al adaptar un bloque conserva la procedencia, sincroniza el inicio respecto a la narración y revalida. Localiza los recursos de la composición de forma que ningún script descargue ni publique insumos del proyecto.

En Remotion selecciona la composición nativa de OpenMontage o authoring atelier. Atelier usa `edit_decisions.bespoke` con `entry`, `composition_id`, `art_direction`, `public_dir`, `props_path` y `concurrency`. El entry, los props y los archivos entregables se conservan bajo el proyecto. El agrupamiento en secuencias debe ocurrir con tiempos medidos. Para los bloques de narración usa transcripción por palabra donde haya modelo o referencias temporales de las pistas.

El informe de revisión requiere cuatro fotogramas reales bajo el proyecto. Sus rutas se guardan en `final_review.checks.visual_spotcheck.frame_paths`. Declara fallas si quedaron textos recortados, imágenes ausentes, silencios imprevistos, transiciones rotas o pérdida de continuidad. `montage inspect` confirma la identidad del candidato y sus propiedades técnicas. Una exportación local requiere los resultados de las dos revisiones.

Analizar una referencia produce métricas de eventos, cortes y apariencia, con hoja de contactos y señal de audio. La interpretación amplía los campos `structure`, `camera`, `transitions`, `composition`, `type`, `lighting`, `sound`, `music`, `effects`, `sync`, `motion`, `subtitles` y `adaptation`. Distingue lo medido de la interpretación. No confundas reproducción del estilo con clonación de personas, voces o secuencias.

Junto a `final_review`, entrega `creative_observations` con diez claves. Usa `narrativa`, `hook`, `arte`, `legibilidad`, `ritmo`, `animacion`, `transiciones`, `sonido`, `continuidad` y `sincronia`. Cada una requiere `score` de 1 a 5 y `evidence` con un momento, ruta de fotograma o comprobación audiovisual concreta. Las observaciones se archivan por separado del esquema de upstream.

Para reutilizar el compositor stock de Remotion elige `composition_mode: "templated"`, `renderer_family: "explainer-data"` y describe piezas por ID de corte en `metadata.framecraft_components`. El adaptador valida `bar_chart` con `chartData: [{label,value}]` y `title`, `text_card` o `hero_title` con `text`. OpenMontage instancia sus componentes React originales. Usa los formatos de salida que admite el perfil nativo y comprueba su composición. Atelier sigue disponible para composiciones originales.
