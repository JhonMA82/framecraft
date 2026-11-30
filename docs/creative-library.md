# Creative Library

El catálogo local de Frame Craft selecciona grupos de recursos por estilo. `framecraft styles` lista
los slugs vigentes. `montage start --style SLUG` fija el pipeline y el renderer iniciales;
`--renderer` puede sustituir el renderer si el método lo requiere. Sin `--style` se usa la configuración;
`auto` elige por palabras de la intención. `montage next ID` devuelve las rutas instaladas de
skills y recetas junto a la skill original de la etapa. El agente abre los recursos relevantes y
sigue las referencias locales que necesite. El usuario ve una sola skill, Frame Craft Director.
Las copias de terceros se obtienen al instalar desde sus commits fijados. Sus archivos y avisos
permanecen dentro de la instalación personal.

## Aplicar estilos

| Estilo (`--style`) | Pipeline · renderer | Narrativa y composición | Audio, montaje y revisión |
| --- | --- | --- | --- |
| Viral Explainer · `viral-explainer` | `animated-explainer` · HyperFrames | Abre con un contraste visible. Aplica Talkcraft a la estructura de escenas y añade un bloque GSAP por golpe informativo. | Marca transitorios de voz, pausa para revelar el dato y controla densidad de texto. |
| Science 3D · `science-3d` | `animated-explainer` · Remotion | Presenta forma, mecanismo y causa. Usa Manim/Three.js como técnicas opcionales, y compón diagramas, cortes o escenas parametrizadas sobre fuentes. | Narra una causa por plano; verifica leyenda, orientación, escala y flechas. La muestra del corazón es un diagrama 2D animado. |
| Cinematic Documentary · `cinematic-documentary` | `documentary-montage` · Remotion | Parte de la pregunta temática del pipeline documental. Define capa de archivo, recorrido y contrapunto visual. Consulta los movimientos de profundidad de Shotcraft. | Sintetiza la voz y añade una cama sutil. Marca reconstrucciones, evita ruido que tape voz y revisa la secuencia cronológica. |
| Editorial Collage · `editorial-collage` | `hybrid` · Remotion | Monta medio contextual con rótulo editorial y fuente. Pasa de dato aislado a escala comparable. | Deja tiempo de lectura. Emplea golpes sonoros sobrios y atribuye cifras y periodos en pantalla. |
| Data Storytelling · `data-storytelling` | `animated-explainer` · Remotion | Utiliza BarChart, LineChart u otro componente de OpenMontage. Escala común, referencia estable y unidades desde el primer gráfico. | Sincroniza entradas de ejes y datos con la narración. Comprueba cero/denominador y legibilidad móvil. |
| Animated Maps · `animated-maps` | `animated-explainer` · Remotion | Carga geometría autorizada, fija proyección y encuadre. Usa técnicas oficiales de mapas donde el proyecto lo permita. | Anima ubicación y recorrido, mantén un total estable de fotogramas y comprueba polígonos, escala y rótulos. |
| Kinetic Typography · `kinetic-typography` | `animated-explainer` · HyperFrames | Alterna frase breve, silencio y resolución. Selección de ritmo según Talkcraft y Motionmaxxing. Usa el bloque hw-title adaptado y capas GSAP. | Haz coincidir entradas con acentos de la voz. Comprueba bordes, contraste, permanencia y composición en pausas. |
| Isometric Explainer · `isometric-explainer` | `animated-explainer` · Remotion | Congela punto de vista y separa sistemas por profundidad. Emplea escenas Three.js o diagramas isométricos si aportan semántica. | Conserva la relación entrada → proceso → salida. Usa paneo o máscara cuando cambie el foco. |
| Ink Animation · `ink-animation` | `animation` · HyperFrames | Reproduce gesto con contornos vectoriales, dibujos de recorrido y un acento. Anima contacto antes que el relleno. | El trazo debe conservar peso y legibilidad entre poses; el sonido acentúa la aparición. |
| Mystery Documentary · `mystery-documentary` | `documentary-montage` · Remotion | Ordena objeto, evidencia e hipótesis; aplica profundidad y transición Shotcraft. | Controla el silencio, identifica recreaciones y diferencia incertidumbre de hecho. |
| Animated Story · `animated-story` | `animation` · Remotion | Define objetivo, obstáculo, giro y final. Mantén silueta de personaje, escala y utilería. Usa Motion Canvas/Three.js como técnica según la escena. | Sincroniza acciones y golpes; comprueba orientación, gesto y continuidad. |
| Avatar Presenter · `avatar` | `avatar-spokesperson` · Remotion | Sujeta el personaje a captura o avatar autorizado. Alterna plano medio frontal, recurso contextual y retorno. Consulta Avatar Skills para dirección de cámara, B-roll y voz. | Revisa labios, dicción, presencia y montaje del B-roll. La muestra usa ilustración animada por volumen de voz. |
| Premium Commercial · `premium-commercial` | `cinematic` · HyperFrames | Al principio se ve el producto. Demuestra uno o dos beneficios por acción y reserva el mayor contraste para la marca. | La calidad del movimiento y la sincronía deben responder a la promesa; usa revisión de Motionmaxxing y Shotcraft. |
| Faceless · `faceless` | `hybrid` · Remotion | Conecta cada frase con plano de lugar, detalle, archivo o esquema. La continuidad la da la voz y una gramática visual constante. | Retira recursos ambiguos, comprueba originalidad, ritmo y derechos de montaje. |

## Recursos ejecutables y procedencia

- HyperFrames Registry incorpora composición, HTML y lock. La muestra tipográfica adapta el texto del bloque `hw-title`, localiza GSAP y monta el bloque sobre un timeline original. El lock y el checksum registran el archivo descargado.
- Remotion de OpenMontage acepta componentes nativos y authoring personalizado. `recipes/visual-sequences.tsx` es una receta original parametrizada para fixtures. La reutilización de mapas en la muestra proviene de d3-geo, topojson-client y world-atlas del composer nativo.
- Agentic Video Foundry y Avatar Skills se cargan en contexto cuando aplican. Sus recomendaciones no pueden iniciar pagos ni acceder a cuentas por fuera del broker.
- Talkcraft se instala únicamente para lectura privada siguiendo su licencia, sin incorporar código o recursos a la distribución pública. Motionmaxxing, Shotcraft y Animation Skills se leen como instrucciones operativas. Las muestras demuestran técnicas de este conjunto, no ejecución de todos sus scripts.
- El catálogo Awesome Agent Motion Skills permite buscar capacidades adicionales. Las licencias de las páginas externas se comprueban por separado.

La [matriz](architecture/upstream-integration-matrix.md) identifica origen, ruta de acceso y límites de cada recurso.
