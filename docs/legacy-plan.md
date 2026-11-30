# Contrato del pipeline legado (`plan.json`)

> **Documento histórico.** Aplica solo a proyectos creados con `framecraft new` y ejecutados con
> `run`, `resume` o `regenerate`. Las producciones nuevas usan `framecraft montage` y los esquemas
> de OpenMontage; consulta el [flujo](flow.md) y la [referencia](reference.md). Para reutilizar el
> proyecto en la ruta nativa o respaldar el estado, consulta la [guía de migración](migration.md).

La intención y la configuración efectiva quedan en `project-manifest.json`. La investigación, la
estrategia, el guion y la dirección artística son trabajo del agente anfitrión. No envíes una ficha
sin elaborar como si fuera un plan.

`plan.json` acepta schema 1. Ejemplo abreviado:

```json
{
  "schema": 1,
  "title": "Cuando tiembla la Tierra",
  "style": "science-3d",
  "audience": "Público general",
  "hook": "La Tierra puede moverse de golpe después de años de tensión",
  "direction": "Corte transversal, paleta cobre y negro, flechas sobre la interfaz",
  "description": "Cómo se libera la energía acumulada en una falla.",
  "sources": [
    {"id":"usgs","title":"USGS Science of Earthquakes","url":"https://www.usgs.gov/programs/earthquake-hazards/science-earthquakes","claim":"La energía liberada se propaga en ondas sísmicas."}
  ],
  "scenes": [
    {"id":"falla","title":"Energía en la falla","speech":"La energía acumulada se libera cuando las rocas se deslizan.",
     "technique":"diagram","prompt":"Flujo de tensión a desplazamiento y ondas","labels":["Tensión","Falla","Ondas"],
     "transition":"cut","sources":["usgs"]}
  ]
}
```

| Técnica | Recursos |
| --- | --- |
| `title`, `diagram` | Rótulo. En diagrama usa hasta cinco `labels` breves. |
| `chart` | `bars` de 2–6 objetos `{label,value}`, `unit` y fuente. En ejercicios ficticios marca `illustrative: true`. |
| `map` | `media` GeoJSON local WGS84 y `license`. |
| `external` | `media` imagen o clip local y `license`. |
| `image`, `video` | `prompt` del plano. |
| `image-video` | `prompt` para la imagen y `motion_prompt` para la animación. Opcional `lip_sync: true`. |
| `avatar` | `prompt` del presentador original generado. Anima con narración. |

Opciones por escena. `spoken_text` define pronunciaciones, `audio` usa voz de `inputs/`, `captions`
admite objetos `{start,end,text}` con segundos locales, `edit_prompt` y `upscale: true` procesan
imágenes, `sfx` define el efecto, `transition` admite `cut` o `dip`. `music` en el plan define la
pista ambiental generada. Asegura que el vídeo generativo sea viable en ráfagas de 5–10 s. La mezcla
limita picos y coloca música y efectos bajo la voz.

Guarda la revisión con `reviewer`, `notes`, lista `critical` y `scores` con diez claves de 1 a 5.
Las claves son `clarity`, `hook`, `continuity`, `composition`, `legibility`, `pace`, `transitions`,
`sound`, `character_consistency` y `style`. Cita fotogramas o intervalos en las notas. Solo se
publica localmente `final.mp4` al aprobar revisión técnica y creativa.

Para diagramas sísmicos, `visualization` admite `fault` o `waves` y genera un corte transversal con
rótulos. En composición propia, copia el render autorizado a `inputs/` y referencia `external` para
conservarlo al reeditar.

Las pistas locales viven en `inputs/`. Elige `music_file` con `music_license` en el plan y
`sfx_file` con `sfx_license` por escena cuando ya dispongas de una pista autorizada.
