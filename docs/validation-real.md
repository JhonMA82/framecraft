# Validación con credenciales propias

La producción de esta entrega usa transportes simulados y medios locales. Las cuentas, claves y solicitudes de generación reales se prueban solamente en el equipo del propietario.

1. Instala con `uv run --locked install.py`. Confirma `framecraft doctor` y `framecraft montage doctor`.
2. Carga `FAL_KEY` en el entorno del agente. Verifica presencia mediante doctor; la clave no se imprime. Mantén las claves fuera de composiciones y del checkout de OpenMontage.
3. Revisa `framecraft montage models`, sus endpoints y [tarifas oficiales fal](https://fal.ai/pricing). El coste total depende del insumo, duración, unidad y modelo. El broker vuelve a consultar tarifa antes de la reserva cuando aplica.
4. Solicita al Director un video corto con narración, imagen y movimiento. Autoriza su perfil de riesgo con topes por modelo. La cuenta fal permite configurar las tres en el entorno de un mismo proyecto.
5. Consulta `framecraft cost ID` y Backlot. Verifica que en caso de reconexión por timeout se retoma el polling del acuse remoto cuando existe. Concilia con el panel del proveedor cuando no pueda determinarse el resultado.

| Prueba | Capacidad y modelo de ejemplo | Exposición |
| --- | --- | --- |
| Voz en español | `tts` con `voice-fal` | Coste de caracteres o unidad documentada. |
| Imagen y edición | `image` con `native-flux` o `image-edit` con `native-flux-edit` | Cada solicitud y resultado se incluyen en el alcance. Reutiliza criterios visuales y recursos propios. |
| Vídeo e imagen a vídeo | `video` con `native-kling` o `image-video` con `native-kling-motion` | La cotización considera la duración seleccionada. Usa un clip de prueba corto y una autorización clara. |
| Avatar y labios | `avatar` con `omni-avatar` o `lip-sync` con `sync-lips` | Comprueba permisos de identidad, duración de medios y tarifa antes de enviar. |
| Música y ambiente | `music` con `studio-music`, `sfx` con `studio-sfx` | Se reserva cada pista por separado. |
| Voz directa | `voice-eleven` con `ELEVENLABS_API_KEY` | Requiere confirmar tope manual, ID de voz válido y condiciones de la cuenta. |

Para autorizar un proyecto ya creado y con coste estimado, forma el comando con los importes reales y decisiones del operador:

```text
framecraft montage authorize ID --usd TOTAL --cap voice-fal=TOPE_VOZ --cap native-flux=TOPE_IMAGEN --cap native-kling=TOPE_VIDEO
```

En `assets` el Director llama `framecraft montage generate ID ARCHIVO` con el contrato documentado en la skill. Si existe una reserva incierta, no uses otro proveedor para enviar de nuevo el mismo pedido hasta resolverla. Cada revisión comercial usa un índice `revision` si el alcance autoriza regenerar. Cierra el video con `montage render`, el informe de inspección y revisión del Director. Nunca interpretes una estimación como cobro confirmado.

Comprueba la transcripción con `framecraft transcribe voz.wav --device cpu` y luego `--device cuda`. El diagnóstico prueba NVENC con un fotograma. La disponibilidad de CUDA y de NVENC es independiente y depende de los controladores.
