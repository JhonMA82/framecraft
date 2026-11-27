"""Filesystem, configuration, and input contracts."""
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

VERSION = '1.0.0'
DATA = Path(__file__).parent / 'data'
HOME = Path(os.environ.get('FRAMECRAFT_HOME', Path.home() / '.framecraft')).expanduser().resolve()
DEFAULT = {
    'projects': str(HOME / 'projects'), 'language': 'es-MX', 'region': 'MX', 'voice': 'Aria',
    'width': 1080, 'height': 1920, 'fps': 30, 'duration': 60, 'style': 'auto',
    'autonomy': 'automatic', 'renderer': 'auto', 'encoder': 'auto',
    'transcription': 'auto', 'whisper_model': 'small', 'whisper_device': 'auto',
    'models': {}, 'providers': ['fal'], 'budget_usd': '0', 'retry_reserve_pct': 15,
    'regeneration': True, 'fallback': False, 'min_quality': 3, 'authorization_hours': 24,
    'brand': {}, 'editorial_rules': [], 'audience': '', 'theme': '',
}
ID = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
TECHNIQUES = {'title', 'diagram', 'chart', 'map', 'image', 'image-video', 'video', 'avatar', 'external'}


class Error(Exception):
    pass


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def save(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise Error('Use un identificador de 1–64 caracteres: letras minúsculas, números y guiones.')
    return value


def local_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise Error('La ruta sale del directorio de trabajo.')
    return path


def config(channel=None):
    location = HOME / 'config.json'
    persisted = read(location) if location.exists() else {}
    if persisted.pop('schema', 1) != 1:
        raise Error('Versión de configuración incompatible.')
    profile = read(HOME / 'channels' / (identifier(channel) + '.json')) if channel else {}
    result = DEFAULT | persisted | profile
    extra = set(result) - DEFAULT.keys()
    if extra:
        raise Error('Opciones desconocidas: ' + ', '.join(sorted(extra)))
    validate_config(result)
    return result


def validate_config(c):
    for key, options in {
        'autonomy': ['automatic', 'assisted', 'director'], 'renderer': ['auto', 'ffmpeg', 'hyperframes'],
        'encoder': ['auto', 'cpu', 'nvenc'], 'transcription': ['auto', 'whisper', 'scene'],
        'whisper_device': ['auto', 'cpu', 'cuda'],
    }.items():
        if c[key] not in options:
            raise Error(f'Valor de {key} no disponible.')
    for key, low, high in [('width', 240, 3840), ('height', 240, 3840), ('fps', 15, 60),
                           ('duration', 3, 600), ('retry_reserve_pct', 0, 95),
                           ('min_quality', 1, 5), ('authorization_hours', 1, 720)]:
        if type(c[key]) is not int or not low <= c[key] <= high:
            raise Error(f'Valor fuera de rango para {key}.')
    if not .35 <= c['width'] / c['height'] <= 3:
        raise Error('La relación de aspecto debe estar entre 0.35 y 3.')
    if c['width'] % 2 or c['height'] % 2:
        raise Error('Ancho y alto deben ser pares.')
    if c['style'] not in {'auto', *styles()}:
        raise Error('Estilo desconocido.')
    if (not isinstance(c['editorial_rules'], list) or not all(isinstance(x, str) for x in c['editorial_rules'])
            or not all(isinstance(c[k], str) for k in ('audience', 'theme'))):
        raise Error('Reglas editoriales, tema o audiencia inválidos.')
    if any(type(c[k]) is not bool for k in ('fallback', 'regeneration')):
        raise Error('fallback y regeneration deben ser booleanos.')
    if not isinstance(c['models'], dict) or not isinstance(c['brand'], dict):
        raise Error('models y brand deben ser objetos.')
    if not isinstance(c['providers'], list) or not all(isinstance(p, str) for p in c['providers']) or set(c['providers']) - {'fal', 'elevenlabs'}:
        raise Error('providers admite fal y elevenlabs.')
    for k in ('projects', 'region', 'language', 'voice', 'style', 'whisper_model'):
        if not isinstance(c[k], str) or not c[k].strip():
            raise Error(f'{k} requiere texto.')
    from .ledger import money
    money(c['budget_usd'])


def project_path(project):
    return Path(config()['projects']).expanduser().resolve() / identifier(project)


def native_env():
    # Upstream HyperFrames supports explicit local opt-out; apply it before every launch.
    env = {k: v for k, v in os.environ.items() if not re.search(r'(KEY|TOKEN|SECRET|PASSWORD|AUTH)', k, re.I)}
    return env | {'DO_NOT_TRACK': '1', 'HYPERFRAMES_NO_TELEMETRY': '1'}


def run(argv, cwd=None, timeout=300, check=True):
    env = native_env()
    try:
        result = subprocess.run([str(x) for x in argv], cwd=cwd, env=env,
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Error(f'{Path(argv[0]).name} excedió el tiempo de ejecución.') from None
    except FileNotFoundError:
        raise Error(f'Herramienta no instalada: {argv[0]}.') from None
    if check and result.returncode:
        raise Error(f'{Path(argv[0]).name} terminó con error: {result.stderr[-650:].strip()}')
    return result


@contextlib.contextmanager
def project_lock(path):
    with (path / '.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            take = lambda: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            release = lambda: msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            take = lambda: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            release = lambda: fcntl.flock(lock, fcntl.LOCK_UN)
        try:
            take()
        except OSError:
            raise Error('Ya hay un proceso modificando este proyecto.') from None
        try:
            yield
        finally:
            release()


def event(path, stage, message):
    journal = path / 'history.jsonl'
    with journal.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps({'at': time.time(), 'stage': stage, 'message': str(message)},
                                ensure_ascii=False) + '\n')


def require_text(obj, field, length):
    value = obj.get(field)
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= length or '\x00' in value:
        raise Error(f'{field} requiere texto de hasta {length} caracteres.')
    return value.strip()


def styles():
    return read(DATA / 'styles.json')


def route(intent):
    patterns = [('faceless', r'faceless|sin presentador|sin rostro'),
                ('avatar', r'avatar|presentador|talking.head'),
                ('kinetic-typography', r'tipograf[ií]a cin[eé]tica|kinetic typography|texto cin[eé]tico'),
                ('ink-animation', r'animaci[oó]n en tinta|ink animation|dibujo progresivo'),
                ('isometric-explainer', r'isom[eé]tric|isometric|vista explosionada'),
                ('animated-maps', r'mapa|geograf|animated map'),
                ('mystery-documentary', r'misterio|mystery'),
                ('editorial-collage', r'editorial|noticia|collage'),
                ('data-storytelling', r'estad[ií]st|datos|gr[aá]fica|data storytelling'),
                ('animated-story', r'cuento|historia animada|animated story'),
                ('premium-commercial', r'anuncio|publicidad|commercial'),
                ('cinematic-documentary', r'documental|hist[oó]ric|documentary'),
                ('science-3d', r'ciencia|cient[ií]fic|coraz[oó]n|circulaci[oó]n|terremoto|volc[aá]n|f[ií]sica|science')]
    for style, pattern in patterns:
        if re.search(pattern, intent, re.I):
            return style
    return 'viral-explainer'


def validate_plan(plan, settings, path=None):
    if not isinstance(plan, dict) or plan.get('schema') != 1:
        raise Error('El plan requiere schema: 1.')
    for key, limit in [('title', 100), ('audience', 300), ('hook', 500), ('direction', 1500), ('description', 3000)]:
        require_text(plan, key, limit)
    if plan.get('style', settings['style']) not in styles():
        raise Error('Estilo fuera del catálogo.')
    sources = plan.get('sources', [])
    if not isinstance(sources, list):
        raise Error('sources debe ser una lista.')
    seen = set()
    for source in sources:
        sid = identifier(source.get('id'))
        if sid in seen:
            raise Error('Fuente repetida.')
        seen.add(sid)
        require_text(source, 'title', 250)
        if not re.match(r'^https?://[^\s]+$', require_text(source, 'url', 2048)):
            raise Error('URL de fuente inválida.')
        require_text(source, 'claim', 1200)
    scenes = plan.get('scenes', [])
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 50:
        raise Error('El storyboard necesita entre 1 y 50 escenas.')
    ids = set()
    for scene in scenes:
        sid = identifier(scene.get('id'))
        if sid in ids:
            raise Error('ID de escena repetido.')
        ids.add(sid)
        require_text(scene, 'title', 90)
        require_text(scene, 'speech', 1000)
        if scene.get('spoken_text'):
            require_text(scene, 'spoken_text', 1000)
        if scene.get('technique') not in TECHNIQUES:
            raise Error(f'Técnica no reconocida en {sid}.')
        if scene.get('technique') in {'image', 'image-video', 'video', 'avatar', 'diagram'}:
            require_text(scene, 'prompt', 2000)
        if scene.get('transition', 'cut') not in {'cut', 'dip'}:
            raise Error('Transición no reconocida.')
        refs = scene.get('sources', [])
        if not isinstance(refs, list) or not set(refs) <= seen:
            raise Error(f'Fuente inexistente en {sid}.')
        for field in ('media', 'audio', 'sfx_file'):
            if scene.get(field) and path:
                media = local_path(path / 'inputs', scene[field])
                if not media.is_file():
                    raise Error(f'Falta {field} para {sid} en inputs/.')
        if scene['technique'] == 'external':
            require_text(scene, 'media', 300)
            require_text(scene, 'license', 300)
        if scene['technique'] == 'chart':
            bars = scene.get('bars', [])
            if not isinstance(bars, list) or not 2 <= len(bars) <= 6:
                raise Error('Un gráfico debe tener entre 2 y 6 barras.')
            for bar in bars:
                require_text(bar, 'label', 18)
                value = bar.get('value')
                if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value < 1e15:
                    raise Error('Las barras requieren valores finitos no negativos.')
            require_text(scene, 'unit', 32)
            if not refs and not scene.get('illustrative'):
                raise Error('Una gráfica factual necesita fuentes.')
        if scene['technique'] == 'map':
            require_text(scene, 'media', 300)
            require_text(scene, 'license', 300)
        if scene.get('technique') == 'diagram':
            labels = scene.get('labels', [])
            if not isinstance(labels, list) or len(labels) > 5:
                raise Error('Un diagrama admite hasta cinco etiquetas.')
            for label in labels:
                require_text({'label': label}, 'label', 17)
        for field in ('sfx', 'motion_prompt', 'edit_prompt'):
            if scene.get(field):
                require_text(scene, field, 900)
        if (scene.get('edit_prompt') or scene.get('upscale')) and scene['technique'] not in {'image', 'image-video', 'avatar'}:
            raise Error('Edición y escalado requieren una escena con imagen generada.')
        if scene.get('lip_sync') and scene['technique'] != 'image-video':
            raise Error('La sincronización de labios requiere image-video.')
        if scene.get('audio'):
            require_text(scene, 'audio', 300)
        if scene.get('sfx_file'):
            require_text(scene, 'sfx_file', 300)
            require_text(scene, 'sfx_license', 300)
            if scene.get('sfx'):
                raise Error('Elige un efecto generativo o un archivo de efecto local.')
        if 'visualization' in scene and (scene['technique'] != 'diagram' or scene['visualization'] not in {'fault', 'waves'}):
            raise Error('Visualización de diagrama no reconocida.')
        if 'captions' in scene:
            cues = scene['captions']
            if not isinstance(cues, list) or not cues:
                raise Error('Captions requiere al menos una entrada.')
            previous = 0
            for cue in cues:
                start, end = cue.get('start'), cue.get('end')
                if (type(start) not in (int, float) or type(end) not in (int, float)
                        or not math.isfinite(start) or not math.isfinite(end)
                        or not previous <= start < end <= settings['duration']):
                    raise Error('Tiempos de subtítulos manuales inválidos.')
                text = require_text(cue, 'text', 90)
                if '\n' in text or '\r' in text:
                    raise Error('Usa una sola línea por entrada manual de subtítulos.')
                previous = end
    if plan.get('music'):
        require_text(plan, 'music', 900)
    if plan.get('music_file'):
        require_text(plan, 'music_file', 300)
        require_text(plan, 'music_license', 300)
        if plan.get('music'):
            raise Error('Elige una pista musical generativa o local.')
        if path and not local_path(path / 'inputs', plan['music_file']).is_file():
            raise Error('Falta la pista musical local en inputs/.')
    return plan
