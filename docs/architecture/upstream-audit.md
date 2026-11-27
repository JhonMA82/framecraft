# Auditoría de upstream

Fecha de consulta en México: 26 de noviembre de 2026. Se leyeron los checkouts de auditoría indicados abajo. El lock conserva el commit auditado y distingue cada repositorio de las dependencias efectivas.

## OpenMontageInc/OpenMontage

Commit [2e003e65fa99a0f329478a2c1cdcf26bc481933a](https://github.com/OpenMontageInc/OpenMontage/tree/2e003e65fa99a0f329478a2c1cdcf26bc481933a). Licencia: AGPL-3.0.

**Capacidades.** Motor de producción guiado por Agent Guide. Pipelines YAML, BaseTool, checkpoint, caché, estilos, adaptadores, catálogo de precios, Flash/FLUX/TTS según catálogo y Backlot read-only.

**Límites.** Inspeccionados AGENT_GUIDE, config, pipeline_defs, lib, tools/cost_tracker.py, tools/provider_jobs.py, tools/video/video_compose.py y Backlot. Contratos rígidos para selección humana de motores y fallbacks. Backlot exige sus propios artefactos.

**Decisión.** Referencia de contratos. Ejecutar FFmpeg/HyperFrames directamente y usar SQLite para autorización transaccional. Evita heredar aprobaciones incompatibles y replicar dos estados.

**Riesgos.** Cambios en Backlot y matriz de herramientas no se trasladan a Frame Craft.

## heygen-com/hyperframes

Commit [8a6e87fbe86fa9289bb7c1bb9ec4595e2d72ab24](https://github.com/heygen-com/hyperframes/tree/8a6e87fbe86fa9289bb7c1bb9ec4595e2d72ab24). Licencia: Apache-2.0.

**Capacidades.** CLI de composición HTML, runtime, GSAP, registry, Studio, inspección y estilo a partir de vídeo.

**Límites.** Node ≥22 y Chromium. Algunas funciones requieren red o cuenta y la CLI incluye telemetría configurable.

**Decisión.** Render y Studio locales, versión 0.9.102 fijada. Salida editable en HTML por escena. Integración sin registrar sus skills globalmente.

**Riesgos.** Disponibilidad de Chrome, fuentes y rendimiento por plataforma. Opt-out antes de cada ejecución.

## remotion-dev/remotion

Commit [19e4da7c86fa1140eabb452fefe37cd0d803ad86](https://github.com/remotion-dev/remotion/tree/19e4da7c86fa1140eabb452fefe37cd0d803ad86). Licencia: Remotion License.

**Capacidades.** Composición React; render, Studio, gráficos, movimiento y subtítulos.

**Límites.** Términos específicos; uso individual elegible según LICENSE.md. El propio upstream anuncia cambios para 5.0. Duplica un motor a mantener.

**Decisión.** Referencia; sin runtime por defecto. HTML+CSS y FFmpeg cubren el flujo integrado.

**Riesgos.** Un futuro adaptador React exige auditar versión, condiciones y bundles.

## remotion-dev/skills

Commit [a3f4098a2afd0e13f6a6f8c8760e275f75457ea9](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9). Licencia: Sin licencia raíz verificada.

**Capacidades.** Guía Remotion con reglas de interpolación, layout, secuencias y media.

**Límites.** El checkout separado carece de LICENSE raíz. Revisar licencias por recurso.

**Decisión.** Lectura como referencia; sin redistribuir.

**Riesgos.** No atribuir licencia de un repositorio a cada recurso de otro.

## FFmpeg/FFmpeg

Commit [73de9781b6319e0051249b73e7d9b4c09451edf2](https://github.com/FFmpeg/FFmpeg/tree/73de9781b6319e0051249b73e7d9b4c09451edf2). Licencia: LGPL-2.1+; opciones GPL según build.

**Capacidades.** Decodificación, filtros, composición, concat, AAC/H.264, análisis, subtítulos y NVENC.

**Límites.** Filtros y codecs dependen de build; NVENC depende de driver y GPU.

**Decisión.** Herramienta del sistema, invocada mediante argumentos. Validada 7.1.5 en Linux.

**Riesgos.** Builds sin librsvg, libass o libx264 bloquean el diagnóstico.

## ZetaZeroHub/agentic-video-foundry

Commit [10226bd24005e4aabeb26caa3ab7c9f9db7abbed](https://github.com/ZetaZeroHub/agentic-video-foundry/tree/10226bd24005e4aabeb26caa3ab7c9f9db7abbed). Licencia: MIT.

**Capacidades.** Producción guiada, referencias audiovisuales existentes y comprobaciones de montaje.

**Límites.** Colección de procedimientos y dependencias según workflow.

**Decisión.** Reutilización de ideas de hoja de contactos y revisión por plano. Sin instalar un segundo director.

**Riesgos.** Las referencias de terceros conservan sus propias condiciones.

## puntorigen/avatar-skills

Commit [8d0c1d0de848c3b189b99763396a688877f7ceb0](https://github.com/puntorigen/avatar-skills/tree/8d0c1d0de848c3b189b99763396a688877f7ceb0). Licencia: MIT.

**Capacidades.** Avatares, sincronía, transcripción, edición por rule of six, B-roll, música y SFX.

**Límites.** Varias skills enlazan proveedores y stacks adicionales.

**Decisión.** Referencia creativa de B-roll, continuidad y revisión. La implementación usa el adaptador fal y un solo contrato de producción.

**Riesgos.** Consentimiento de imagen y voz y condiciones de modelos.

## VisualxIntelligence/motion-tools-and-skills

Commit [0d00fd179880bad18b8ce479ead8c010070496c2](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/0d00fd179880bad18b8ce479ead8c010070496c2). Licencia: MIT.

**Capacidades.** Encuestas de práctica, SOURCES, herramientas y clasificación de técnicas.

**Límites.** Índice mezcla materiales de origen diverso.

**Decisión.** Referencias para descubrimiento creativo.

**Riesgos.** Licencia del índice no cubre destinos enlazados.

## Hmzbo/animation-skills

Commit [42dd41ec0b700999d2d013f19affa3c72333f265](https://github.com/Hmzbo/animation-skills/tree/42dd41ec0b700999d2d013f19affa3c72333f265). Licencia: MIT.

**Capacidades.** Ejemplos, plantillas y conocimiento de Manim/Remotion.

**Límites.** Otro motor y dependencias para animaciones matemáticas.

**Decisión.** Referencia de dirección visual, sin copiar recursos ni sumar motor.

**Riesgos.** Fuentes de demos pueden diferir.

## iart-ai/motion-skills

Commit [e8ba1f4eb2bcca3d1639d7545b9cd2bcfe4a3c6f](https://github.com/iart-ai/motion-skills/tree/e8ba1f4eb2bcca3d1639d7545b9cd2bcfe4a3c6f). Licencia: MIT.

**Capacidades.** Skill y conectores iArt para animación asistida.

**Límites.** Parte de la experiencia requiere servicio externo.

**Decisión.** Referencia. Sin conector obligatorio.

**Riesgos.** Operación externa, coste y retención adicional.

## Vincentwei1021/video-talkcraft

Commit [57300498a46db6e55a3d824f5555265da1e5c9cd](https://github.com/Vincentwei1021/video-talkcraft/tree/57300498a46db6e55a3d824f5555265da1e5c9cd). Licencia: Licencia propia; uso no comercial permitido según texto.

**Capacidades.** Presentador, voz y procedimientos para talking-head.

**Límites.** Condiciones específicas y dependencias del workbench.

**Decisión.** Referencia de ritmo y voz con B-roll. No se incorpora su runtime.

**Riesgos.** No asumir compatibilidad con sublicenciamiento ni reutilización de demos.

## Vincentwei1021/video-shotcraft

Commit [1152363da5c824b32dba6d8a2ef7f935b677e445](https://github.com/Vincentwei1021/video-shotcraft/tree/1152363da5c824b32dba6d8a2ef7f935b677e445). Licencia: Apache-2.0.

**Capacidades.** Storyboard, plano, continuidad, workbench y exportación de edición.

**Límites.** Plantillas y UI con stack adicional.

**Decisión.** Referencia para composición y consistencia, sin copiar plantilla.

**Riesgos.** Algunos destinos y assets tienen términos propios.

## Tejashmakwana/motionmaxxing

Commit [8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c](https://github.com/Tejashmakwana/motionmaxxing/tree/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c). Licencia: Apache-2.0.

**Capacidades.** Guía de movimiento, dirección artística, estudios y plantillas.

**Límites.** Necesita curar ejemplos por destino.

**Decisión.** Referencia de ritmo y acentos de animación; instrucciones de Frame Craft de autoría propia.

**Riesgos.** Recursos externos pueden requerir licencia.

## charetterat/awesome-agent-motion-skills

Commit [643c07d28b0e372caa1b5602901739747fcd233e](https://github.com/charetterat/awesome-agent-motion-skills/tree/643c07d28b0e372caa1b5602901739747fcd233e). Licencia: CC BY 4.0 para datos y texto.

**Capacidades.** Índice curado de skills y bibliotecas de movimiento.

**Límites.** No es ejecución; descripciones pueden quedar obsoletas.

**Decisión.** Índice bibliográfico.

**Riesgos.** Los enlaces mantienen licencias independientes.

## can1357/oh-my-pi

Commit [1263bcd83293946b445e0561fc49a464366f0ead](https://github.com/can1357/oh-my-pi/tree/1263bcd83293946b445e0561fc49a464366f0ead). Licencia: MIT.

**Capacidades.** Descubrimiento nativo, comandos de skill, ejecución de herramientas, sesión y prioridades de proveedores.

**Límites.** Recarga y rutas pueden depender de versión/configuración.

**Decisión.** Instala Agent Skill en la raíz nativa de OMP, con rutas nativas equivalentes para Codex y Claude Code.

**Riesgos.** La confirmación de shell y permisos siguen siendo del runtime.

## SYSTRAN/faster-whisper

Commit [6cb639e70786aea42b9233006ae60eaf07190bdb](https://github.com/SYSTRAN/faster-whisper/tree/6cb639e70786aea42b9233006ae60eaf07190bdb). Licencia: MIT; comprobar modelo y pesos.

**Capacidades.** CTranslate2, INT8 CPU, FP16 CUDA, timestamps de palabra.

**Límites.** CUDA 12/cuDNN 9 según versiones actuales. PyAV reciente cambió la API.

**Decisión.** Fijado 1.2.1 y dependencias. FFmpeg normaliza PCM a 16 kHz y el worker entrega timestamps. CPU validada.

**Riesgos.** Descarga inicial de pesos y compatibilidad de CUDA en la estación objetivo.

## Servicios y agentes


| Fuente primaria | Decisión | Riesgo o dependencia |
| --- | --- | --- |
| [AvatarHype](https://avatarhype.ai/es/general) | Referencia comercial pública para idea a reel, referencia a montaje y visuales con voz. | El material propietario y los recursos privados quedan fuera de la integración. |
| [fal Queue](https://fal.ai/docs/api-reference/inference-api/queue/status), [tarifas](https://fal.ai/docs/documentation/model-apis/pricing) | Primer adaptador; IDs, cancelación, descarga sin credenciales, tarifa USD previa y estado incierto persistente. | Los resultados dependen de proveedores aguas arriba y cobertura de tarifas según modelo. |
| [ElevenLabs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert) | Adaptador directo opcional para TTS síncrono. Voz por ID y presupuesto máximo manual verificado por el operador. | Reconexión ambigua sin ID recuperable, la reserva queda bloqueada. |
| [OpenRouter](https://openrouter.ai/docs/api/api-reference/models/get-models) | Los modelos de razonamiento pertenecen a la configuración del agente anfitrión. | Su consumo queda bajo la cuenta del agente. |
| [Higgsfield](https://docs.higgsfield.ai/docs) | Proveedor opcional evaluado; fal cubre los recursos prioritarios. Referencia para transferencia de movimiento. | Clave/secret propios y coste por modelo/comportamiento. |
| [Replicate](https://replicate.com/docs/topics/predictions/create-a-prediction) | Evaluado. Prioridad a un proveedor multimodelo y una sola clave. | Hay modelos con coste de cómputo y TTL de recursos distintos. |
| [Codex](https://learn.chatgpt.com/docs/build-skills), [Claude Code](https://code.claude.com/docs/en/skills) | Compatible por el formato Agent Skills y sus raíces oficiales. | Permisos y comandos de sesión dependen del host. |
