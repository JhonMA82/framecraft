# Informe de entrega correctiva

Base remota verificada de Frame Craft: `f293764e35597e15f2ec7752a26a89fe29df344a`. La corrección está en la rama local `corrective/openmontage`. Las pruebas y los renders de esta entrega se realizaron en Linux, con producción comercial simulada. La rama y los artefactos no se publicaron.

## Qué cambió

| Área | Implementación anterior | Implementación correctiva |
| --- | --- | --- |
| Motor principal | Pipeline Python de Frame Craft y plan propio. | El Director abre las producciones nuevas en OpenMontage. Los manifiestos, esquemas, etapas y checkpoints son los de upstream. La ruta anterior recupera los proyectos legados. |
| Seguimiento | Estado CLI de Frame Craft. | Backlot lee los mismos proyectos y checkpoints. La UI distingue autorización previa de aprobación humana. |
| Composición | Capas simples en HyperFrames y FFmpeg. | Composición atelier con Remotion y HyperFrames por herramientas de OpenMontage. Registry, línea de tiempo con GSAP, diagramas, gráficos, mapas y secuencias por fotograma. |
| Coste | Ledger transaccional y catálogo propio. | Se conserva el ledger, incluidos los casos inciertos y el polling. Se añaden rutas con construcción de carga nativa de OpenMontage. Ninguna herramienta nativa del worker recibe claves de generación. |
| Bibliotecas | Paletas y descripciones. | Instalación local y selección de archivos de upstream por estilo. Archivos, commits, licencias y pruebas indicados en la matriz. |
| Referencias y QA | Métricas básicas y ficha. | Cortes, eventos, contraste, color y transitorios por HyperFrames, interpretación documentada, referencias temporales reutilizadas y revisión vinculada al hash de render. |

## Evidencia de producción

Cada muestra dura aproximadamente 30 segundos y se renderizó mediante el pipeline nativo. La muestra de ciencia es 1080 × 1920 a 30 FPS. Las otras se prepararon a 540 × 960 a 24 FPS para revisión y portabilidad. Video H.264, pista de audio, validación por ffprobe y decodificación. Los proyectos exportados incluyen revisión e informe Backlot. Una prueba adicional de seis segundos ejercitó el componente BarChart original del composer de OpenMontage. El ZIP de evidencia relaciona cada pieza con sus artefactos, hoja de contactos y composición editable.

| Muestra | Motor | Verificación concreta |
| --- | --- | --- |
| El corazón en movimiento | Remotion | Cuatro bloques. Trayectorias de flujo, rótulos y recapitulación. Resolución completa. El esquema es conceptual. |
| El tempo de una frase | HyperFrames | Tres bloques de tipografía cinética. El rótulo manuscrito `Una palabra pesa` se ve en 14.5 s y procede del bloque `hw-title` verificado por checksum. |
| La ciudad entre dos mares | Remotion | Pregunta geográfica, rutas animadas y cierre. Material ilustrativo propio, sin metraje de archivo. |
| La escala cambia el titular | Remotion | Barras y valores animados, referencia de 100 y rótulo de ejercicio ficticio. |
| Luz y la semilla | Remotion | Personaje con identidad consistente y cambio visual del estado de la maceta. |
| México entre dos océanos | Remotion | Polígono de world-atlas proyectado por d3-geo y marcadores animados. Límites generalizados 110m. |
| Cómo viaja una señal | Remotion | Pieza original con ritmo y color derivados del análisis de la referencia. Hoja, lectura y métricas incluidas. |
| La brújula y el norte | Remotion | Ilustración de presentador con boca animada por envolvente de voz, corte a B-roll tipográfico y retorno. |

La voz audible de las muestras es un fixture sintético Flite en inglés. El contenido visual y los títulos están en español. Hay pistas de música y acentos originales generados localmente. Los subtítulos de estas muestras usan ventanas medidas por frase; no constituyen validación de alineación fonética. Faster Whisper se ejecutó por separado en CPU. Los fotogramas de revisión detectaron palabras cortadas y un bloque de Registry invisible en pases iniciales. Se corrigieron y se generaron de nuevo los candidatos afectados.

## Estado por área y límites

| Requisito | Estado y referencia |
| --- | --- |
| OpenMontage y Backlot | Ejecutados. Adaptador en `montage.py`, `montage_worker.py` y parche reproducible. El estado incluido procede del endpoint de Backlot, no de un monitor propio. |
| HyperFrames, Registry, Remotion, FFmpeg | Ejecutados. Renders y código editable en evidencia. Se mantuvo la verificación upstream de HyperFrames. El entorno aislado bloqueó la enumeración de interfaces IPv4; Remotion se probó con una opción local de Node que proporciona información de loopback cuando falla esa enumeración. |
| Recuperación y regeneración | Pruebas nativas de recuperación e invalidación de etapa, con conservación del ledger. El broker incrementa versión por recurso y conserva los demás. La suite anterior también cubre concurrencia y regeneración selectiva. |
| Semántica de autorización | Ejecutada. SQLite único por proyecto o lote. Autorización previa con vencimiento, permisos por modelo/pipeline/renderizador, y aprobaciones explícitas en modo director. |
| Proveedores | Transporte de pago simulado. Reutilización ejecutada de FLUX.3 y Kling O3 para selección/validación. No se realizaron generaciones comerciales. Higgsfield y Replicate no disponen de vía de pago integrada. |
| Estilos y especialización | Catálogo y recursos accesibles. Las ocho piezas prueban diferentes rutas. Los repositorios de conocimiento se usan progresivamente como recursos para el agente, sin pruebas de ejecución de cada script ni de producciones distintas para los 14 estilos. |
| Runtimes y uso mediante lenguaje natural | Instalación verificada de los archivos Agent Skills. La prueba de producción usó fixtures locales y el contrato del Director. Pendiente una sesión interactiva de OMP de intención a entrega, y sesiones equivalentes de Codex y Claude Code. |
| Voz y hardware objetivo | Faster Whisper CPU ejecutado. Voz es-MX, alineación de labios comercial, CUDA y NVENC esperan el equipo y credenciales del propietario. |
| Revisión audiovisual | Hojas y revisión de composición efectivas en las muestras. La escucha estuvo limitada al análisis reproducible de la señal y sus ventanas. Las muestras prueban el funcionamiento y el grado de animación visible, sin certificar calidad comercial o todas las técnicas 3D. |

## Auditoría de seguridad y facilidad de uso

La revisión encontró que la versión inicial de la adaptación de Backlot mostraba aprobación delegada como compuerta omitida. Se añadió una etiqueta separada y una prueba de API. También se comprobó que el render FFmpeg nativo respetara dimensiones y FPS del proyecto. El worker vuelve a leer el ledger en modo de solo lectura y compara el alcance con el recibo. El envío pago conserva reservas inciertas, restringe modelos y usa rutas verificadas. El modo local de las muestras requiere cero cuentas y no llama servicios de generación.

Una instalación del producto prepara los repositorios creativos y sus runtimes en conjunto. Se verifica instalación limpia, reinstalación, diagnóstico y preservación de preferencias. Un entorno nuevo necesita paquetes de sistema, y una producción comercial necesita una cuenta audiovisual fal y una sesión de agente operativa. El usuario describe la intención y concede el alcance. El agente prepara los documentos internos y toma decisiones creativas dentro de ese alcance. Prueba en tu equipo mediante los comandos de [instalación y primer uso](../README.md) y la [validación real](validation-real.md).

La [matriz de integración](architecture/upstream-integration-matrix.md) detalla los recursos y la cobertura ejecutada. La aceptación integral queda abierta en las pruebas y capacidades indicadas como pendientes.
