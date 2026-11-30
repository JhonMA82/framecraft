"""Director interface to the pinned OpenMontage workspace."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from uuid import uuid4

from .core import Error, HOME, config, digest, event, file_hash, identifier, local_path, native_env, project_lock, read, run, save
from . import pipeline, native_creative

PIN = '2e003e65fa99a0f329478a2c1cdcf26bc481933a'
PATCHED = frozenset({
    'backlot/state.py', 'backlot/ui/board.js', 'lib/checkpoint.py',
    'tools/video/hyperframes_compose.py', 'tools/video/video_compose.py',
})
RENDERERS = ('hyperframes', 'remotion', 'ffmpeg')
ROUTES = {
    'viral-explainer': ('animated-explainer', 'hyperframes'),
    'science-3d': ('animated-explainer', 'remotion'),
    'cinematic-documentary': ('documentary-montage', 'remotion'),
    'editorial-collage': ('hybrid', 'remotion'),
    'data-storytelling': ('animated-explainer', 'remotion'),
    'animated-maps': ('animated-explainer', 'remotion'),
    'kinetic-typography': ('animated-explainer', 'hyperframes'),
    'isometric-explainer': ('animated-explainer', 'remotion'),
    'ink-animation': ('animation', 'hyperframes'),
    'mystery-documentary': ('documentary-montage', 'remotion'),
    'animated-story': ('animation', 'remotion'),
    'avatar': ('avatar-spokesperson', 'remotion'),
    'premium-commercial': ('cinematic', 'hyperframes'),
    'faceless': ('hybrid', 'remotion'),
}
PLAYBOOKS = {
    'science-3d': 'clean-professional', 'kinetic-typography': 'flat-motion-graphics',
    'premium-commercial': 'premium-minimalist', 'editorial-collage': 'flat-motion-graphics',
}


def _verify_patch(checkout, state):
    """Reject a managed checkout whose applied patch is missing or altered."""
    patch = Path(__file__).resolve().parents[1] / 'integrations' / 'openmontage' / 'checkpoints.patch'
    fingerprint = state.get('patch_sha256')
    if patch.is_file() and fingerprint is not None and fingerprint != file_hash(patch):
        raise Error('El parche de OpenMontage no coincide con la integración instalada. Reinstala con el instalador.')
    expected = state.get('patched')
    if not expected:
        if not patch.is_file():
            raise Error('No se puede verificar el parche de OpenMontage. Reinstala con el instalador.')
        result = run(['git', '-C', str(checkout), 'apply', '--reverse', '--check', str(patch)], check=False)
        if result.returncode:
            raise Error('El parche de OpenMontage no está aplicado en el checkout. Reinstala con el instalador.')
        return
    if not isinstance(expected, dict) or set(expected) != PATCHED:
        raise Error('El marcador de OpenMontage no permite verificar el parche. Reinstala con el instalador.')
    root = checkout.resolve()
    for name, recorded in expected.items():
        if not isinstance(name, str) or not name:
            raise Error('El marcador de OpenMontage no permite verificar el parche. Reinstala con el instalador.')
        file = (root / name).resolve()
        if (not file.is_relative_to(root) or not file.is_file()
                or file_hash(file) != recorded):
            raise Error('El parche de OpenMontage fue alterado o retirado. Reinstala con el instalador.')


def location():
    explicit = os.environ.get('FRAMECRAFT_OPENMONTAGE')
    if explicit:
        return Path(explicit).resolve()
    marker = HOME / 'openmontage-runtime.json'
    if marker.is_file():
        state = read(marker)
        if state['commit'] != PIN:
            raise Error('Actualiza el checkout nativo con el instalador.')
        checkout = local_path(HOME/'upstream', state['checkout'])
        _verify_patch(checkout, state)
        return checkout
    checkout = HOME / 'upstream' / ('openmontage-' + PIN)
    if checkout.exists():
        _verify_patch(checkout, {})
    return checkout


def interpreter():
    explicit = os.environ.get('FRAMECRAFT_OPENMONTAGE_PYTHON')
    return explicit or str(location() / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python'))


def worker(operation, request=None, directory=None):
    checkout = location()
    if not (checkout / 'AGENT_GUIDE.md').is_file() or not Path(interpreter()).is_file():
        raise Error('OpenMontage requiere la instalación unificada de Frame Craft.')
    env = native_env() | {
        'OPENMONTAGE_PROJECTS_DIR': str(directory or Path(config()['projects']).expanduser().resolve()),
        'PATH': str(HOME / 'hyperframes' / 'node_modules' / '.bin') + os.pathsep + os.environ.get('PATH', ''),
        'REMOTION_DISABLE_TELEMETRY': '1',
        'NEXT_TELEMETRY_DISABLED': '1',
        'npm_config_offline': 'true',
    }
    from .media import hyperframes
    pinned = hyperframes()
    if pinned:
        env['OPENMONTAGE_HYPERFRAMES_BIN'] = pinned
    if (checkout / '.env').exists():
        raise Error('El checkout gestionado de OpenMontage no admite .env. Usa el broker de Frame Craft.')
    if operation == 'backlot':
        subprocess.run([interpreter(), '-m', 'backlot', *request], env=env, cwd=checkout, check=True)
        return {}
    command = [interpreter(), '-I', str(Path(__file__).with_name('montage_worker.py')), str(checkout), operation]
    result = subprocess.run(command, cwd=checkout, env=env, input=json.dumps(request or {}),
                            capture_output=True, encoding='utf-8', timeout=3600)
    for line in reversed(result.stdout.splitlines()):
        if line.startswith('FRAMECRAFT_MONTAGE '):
            payload = json.loads(line.removeprefix('FRAMECRAFT_MONTAGE '))
            if 'error' in payload:
                raise Error(payload['error'])
            return payload
    raise Error(f'Falló OpenMontage ({operation}): {result.stderr[-900:]}')


def root():
    return Path(config()['projects']).expanduser().resolve()


def policy(path, manifest):
    ledger = pipeline.project_ledger(path, manifest)
    record = ledger.policy()
    if not record:
        raise Error('Autoriza el alcance financiero y los renderizadores antes de continuar.')
    permitted = record.get('production', {})
    if not permitted or time.time() > record['expires']:
        raise Error('La autorización de producción no está vigente.')
    return record


def batch_members(scope):
    result = []
    if root().exists():
        for path in root().glob('*/project-manifest.json'):
            manifest = read(path)
            if manifest.get('montage') and manifest.get('scope') == scope:
                result.append(manifest)
    return result


def resolve_resources(style=None, stage=None):
    catalogue = read(Path(__file__).parent / 'data' / 'creative-index.json')
    return native_creative.resolve(HOME, catalogue, style, stage)


def select_stage(path, project):
    info = worker('next', {'id': path.name, 'pipeline': project['montage']['pipeline']}, path.parent)
    resources = resolve_resources(project['settings']['style'], info.get('stage'))
    return info | {'agent_guide': str(location() / 'AGENT_GUIDE.md'),
                   'creative': resources['groups'], 'creative_issues': resources['issues']}


def receipt(path, project, stage):
    record = policy(path, project)
    permitted = record['production']
    settings = project['montage']
    if settings['renderer'] not in permitted['renderers'] or settings['pipeline'] not in permitted['pipelines']:
        raise Error('Pipeline o renderizador fuera de la autorización.')
    return {
        'issuer': 'framecraft', 'project_id': path.name, 'stage': stage, 'policy_digest': digest(record),
        'issued': time.time(), 'expires': record['expires'],
    }


def snapshot(path, project):
    ledger = pipeline.project_ledger(path, project)
    report = ledger.report(path.name)
    policy = ledger.policy() or {'budget': 0}
    group = ledger.report()
    return {
        'total_reserved_usd': report['reserved'] / 1e6,
        'total_spent_usd': report['confirmed'] / 1e6,
        'budget_remaining_usd': (policy['budget'] - group['reserved'] - group['confirmed'] -
                                 group['unknown_upper_estimate']) / 1e6,
    }


def dispatch(argv):
    parser = argparse.ArgumentParser(prog='framecraft montage')
    commands = parser.add_subparsers(dest='command', required=True)
    start = commands.add_parser('start')
    start.add_argument('id')
    start.add_argument('intent')
    start.add_argument('--channel')
    start.add_argument('--batch-id', help=argparse.SUPPRESS)
    start.add_argument('--style', choices=ROUTES)
    start.add_argument('--renderer', choices=RENDERERS)
    start.add_argument('--duration', type=int)
    start.add_argument('--width', type=int)
    start.add_argument('--height', type=int)
    start.add_argument('--fps', type=int)
    start.add_argument('--reference')
    start.add_argument('--autonomy', choices=['automatic', 'assisted', 'director'])
    ref = commands.add_parser('reference')
    ref.add_argument('id')
    ref.add_argument('media', type=Path, nargs='?')
    ref.add_argument('--observations', type=Path)
    board = commands.add_parser('backlot')
    board.add_argument('id', nargs='?')
    board.add_argument('--serve', action='store_true')
    commands.add_parser('doctor')
    commands.add_parser('models')
    commands.add_parser('creative-doctor')
    batch = commands.add_parser('batch')
    batch.add_argument('intents', type=Path)
    batch.add_argument('--channel')
    batch.add_argument('--group')
    for op in ('next', 'authorize', 'submit', 'approve', 'render', 'inspect', 'registry', 'tool', 'invalidate', 'generate', 'state', 'studio', 'switch-renderer', 'creative-use'):
        sub = commands.add_parser(op)
        sub.add_argument('id')
        if op == 'authorize':
            sub.add_argument('--usd', default='0')
            sub.add_argument('--cap', action='append', default=[])
            sub.add_argument('--renderer', choices=RENDERERS, action='append')
            sub.add_argument('--allow-fallback', action='store_true', default=None)
            sub.add_argument('--hours', type=int)
            sub.add_argument('--quality', type=int)
            sub.add_argument('--provider', choices=['fal', 'elevenlabs'], action='append')
            sub.add_argument('--no-regeneration', action='store_true')
        if op == 'switch-renderer':
            sub.add_argument('renderer', choices=RENDERERS)
        if op in {'submit', 'tool', 'generate', 'creative-use'}:
            sub.add_argument('data', type=Path)
        if op == 'invalidate':
            sub.add_argument('stage')
        if op == 'registry':
            sub.add_argument('component')
    args = parser.parse_args(argv)
    op = args.command
    if op == 'doctor':
        return worker('doctor') | {'creative_issues': resolve_resources()['issues']}
    if op == 'creative-doctor':
        return resolve_resources()
    if op == 'models':
        return {'usable': inventory(), 'upstream': worker('models')}
    if op == 'batch':
        items = read(args.intents)
        if not isinstance(items, list) or not 1 <= len(items) <= 25:
            raise Error('El lote requiere de 1 a 25 intenciones.')
        ids = [identifier(item['id']) for item in items]
        if len(ids) != len(set(ids)) or any((root()/item).exists() for item in ids):
            raise Error('IDs duplicados o ya existentes.')
        group = identifier(args.group or 'native-' + uuid4().hex[:9])
        if (root()/'.billing'/f'batch-{group}.sqlite3').exists() or batch_members('batch-'+group):
            raise Error('El grupo del lote ya existe.')
        projects = [dispatch(['start', item['id'], item['intent'], '--batch-id', group,
                              *(['--channel', args.channel] if args.channel else [])]) for item in items]
        return {'group': group, 'projects': projects, 'authorize_from': ids[0]}
    if op == 'reference':
        from .reference import analyze_native, interpret_native
        folder = HOME / 'references' / identifier(args.id)
        if args.observations:
            return interpret_native(folder / 'reference-profile.json', read(args.observations))
        if not args.media:
            raise Error('Indica un archivo de referencia local.')
        analyze_native(args.media.resolve(strict=True), folder)
        return {'profile': str(folder / 'reference-profile.json'), 'contact_sheet': str(folder / 'contact-sheet.png')}
    if op == 'backlot':
        return worker('backlot', ['serve'] if args.serve else ['open'] + ([identifier(args.id)] if args.id else []))
    path = root() / identifier(args.id)
    if op == 'start':
        settings = config(args.channel)
        style = args.style or settings['style']
        if style == 'auto':
            from .core import route
            style = route(args.intent)
        name, selected = ROUTES[style]
        renderer = args.renderer or selected
        settings['style'] = style
        for key in ('duration', 'width', 'height', 'fps', 'autonomy'):
            value = getattr(args, key)
            if value is not None:
                settings[key] = value
        reference = None
        if args.reference:
            reference = HOME / 'references' / identifier(args.reference) / 'reference-profile.json'
            profile = read(reference)
            settings['brand'] = profile['brand_suggestion'] | settings['brand']
        from .core import validate_config
        validate_config(settings)
        worker('doctor')
        scope = 'batch-' + identifier(args.batch_id) if args.batch_id else 'project-' + path.name
        pipeline.initialize(path, args.intent, args.channel, settings, scope=scope)
        manifest = pipeline.project_state(path)
        manifest['montage'] = {'pipeline': name, 'renderer': renderer}
        if reference:
            save(path / 'artifacts-reference.json', read(reference))
        # The canonical OpenMontage checkpoints hold production progress.
        for key in ('state', 'checkpoint'):
            manifest.pop(key, None)
        save(path / 'project-manifest.json', manifest)
        worker('init', {'id': args.id, 'title': args.intent, 'pipeline': name, 'series': args.channel,
                        'playbook': PLAYBOOKS.get(style)}, path.parent)
        return {'path': str(path), **manifest['montage'], **select_stage(path, manifest)}
    project = pipeline.project_state(path)
    if 'montage' not in project:
        raise Error('Este proyecto conserva su formato legado. Crea un proyecto OpenMontage con montage start.')
    if op == 'next':
        return select_stage(path, project)
    if op == 'state':
        return worker('state', {'id': args.id, **project['montage']}, path.parent)
    if op == 'studio':
        from .media import hyperframes
        if project['montage']['renderer'] == 'hyperframes':
            binary = hyperframes()
            if not binary:
                raise Error('HyperFrames no disponible.')
            subprocess.run([binary, 'preview', '--foreground'], cwd=path/'hyperframes', env=native_env(), check=True)
        elif project['montage']['renderer'] == 'remotion':
            edit = read(path/'artifacts/edit_decisions.json')
            composer = location()/'remotion-composer'
            bespoke = edit.get('bespoke', {})
            entry = composer/'projects'/args.id/Path(bespoke.get('entry', 'index.tsx')).name if bespoke else composer/'src/index.tsx'
            args_node = ['npx', '--offline', 'remotion', 'studio', str(entry)]
            if bespoke.get('public_dir'):
                args_node += ['--public-dir', str(local_path(path, bespoke['public_dir']))]
            if bespoke.get('props_path'):
                args_node += ['--props', str(local_path(path, bespoke['props_path']))]
            subprocess.run(args_node, cwd=composer, env=native_env(), check=True)
        else:
            raise Error('Este proyecto de FFmpeg se puede revisar en Backlot.')
        return {}
    with project_lock(path):
        if op == 'authorize':
            from .cli import caps
            if (args.hours is not None and not 1 <= args.hours <= 720
                    or args.quality is not None and not 1 <= args.quality <= 5):
                raise Error('La vigencia o el nivel de calidad están fuera de rango.')
            models = inventory()
            auth = pipeline.build_authorization(project['settings'], args.usd, caps(args.cap, models),
                                               providers=args.provider, fallback=args.allow_fallback,
                                               regeneration=False if args.no_regeneration else None,
                                               hours=args.hours, quality=args.quality, inventory=models)
            members = batch_members(project['scope']) if project['scope'].startswith('batch-') else [project]
            auth['production'] = {'pipelines': sorted({item['montage']['pipeline'] for item in members}),
                                  'renderers': args.renderer or sorted({item['montage']['renderer'] for item in members})}
            pipeline.project_ledger(path, project).bind_policy(auth)
            return auth
        stage_info = select_stage(path, project)
        stage = stage_info['stage']
        if op == 'creative-use':
            return {'recorded': native_creative.record_usage(path, stage, stage_info['creative'], read(args.data))}
        record = policy(path, project)
        request = {'id': args.id, **project['montage'], 'stage': stage, 'scope': project['scope'],
                   'cost': snapshot(path, project), 'settings': project['settings']}
        if stage:
            request['receipt'] = receipt(path, project, stage)
        if stage == 'publish' and op == 'submit':
            request['cost_report'] = pipeline.project_ledger(path, project).report(path.name)
        if op == 'switch-renderer':
            current = project['montage']['renderer']
            if args.renderer == current:
                return {'renderer': current}
            if not record['fallback'] or args.renderer not in record['production']['renderers']:
                raise Error('El cambio de renderizador excede la autorización inicial.')
            request['from_stage'] = 'proposal' if (path/'checkpoint_proposal.json').exists() else 'edit'
            result = worker('invalidate', request, path.parent)
            project['montage']['renderer'] = args.renderer
            save(path/'project-manifest.json', project)
            event(path, 'renderer', f'{current} → {args.renderer} (autorización previa)')
            return result | {'renderer': args.renderer}
        if op == 'submit':
            request['artifacts'] = read(args.data)
        if op == 'invalidate':
            if not record['regeneration']:
                raise Error('La autorización no permite invalidar etapas.')
            request['from_stage'] = args.stage
        if op == 'tool':
            request['tool'] = read(args.data)
        if op == 'registry':
            request['component'] = identifier(args.component)
        if op == 'generate':
            try:
                return generate(path, project, stage, read(args.data), record)
            finally:
                save(path / 'cost-report.json', pipeline.project_ledger(path, project).report(path.name))
        result = worker(op, request, path.parent)
        if op in {'render', 'registry', 'tool'}:
            native_creative.record_tool(path, stage, op, request, result)
        return result


def inventory():
    from .providers import catalog
    return catalog() | read(Path(__file__).parent/'data/native-provider-index.json')


def generate(path, project, stage, input_data, auth):
    from .providers import Provider, RemoteError, choose, input_for
    if stage != 'assets':
        raise Error('La generación comercial pertenece a la etapa assets.')
    slot = identifier(input_data['slot'])
    cap = input_data['capability']
    name, model = choose(cap, project['settings'], auth, inventory=inventory())
    values = {k: input_data[k] for k in ('prompt', 'text', 'seconds', 'aspect') if k in input_data}
    from .providers import data_uri
    lengths = []
    for field, mime in (('image', 'image/png'), ('audio', 'audio/mpeg'), ('video', 'video/mp4')):
        if field in input_data:
            source = local_path(path, input_data[field])
            values[field] = data_uri(source, mime)
            if cap in {'avatar', 'lip-sync'} and field in {'audio', 'video'}:
                from .media import duration
                lengths.append(duration(source, field))
    if cap in {'avatar', 'lip-sync'} and not lengths:
        raise Error('Esta operación requiere una pista de duración medible.')
    seconds = max(lengths) if lengths else values.get('seconds', 5)
    if not isinstance(seconds, (int, float)) or not 0.5 <= seconds <= 190:
        raise Error('Duración del recurso fuera de rango.')
    ext = 'png' if cap in {'image', 'image-edit', 'upscale'} else 'mp3' if cap in {'tts', 'sfx'} else 'wav' if cap == 'music' else 'mp4'
    revision = input_data.get('revision', 0)
    if type(revision) is not int or not 0 <= revision <= 10:
        raise Error('Revisión del recurso fuera de rango.')
    ledger = pipeline.project_ledger(path, project)
    provider = Provider()
    def attempt(model_name, model_data):
        if 'tool' in model_data:
            payload = worker('provider_request', {'route': model_data, 'arguments': values}, path.parent)['payload']
        else:
            payload = input_for(cap, model_data, language=project['settings']['language'], voice=project['settings']['voice'], **values)
        units = float(payload.get('duration', payload.get('duration_seconds', payload.get('seconds_total', seconds))))
        return provider.generate(ledger=ledger, auth=auth, project=path.name, slot=f'{slot}:{revision}',
                                 name=model_name, model=model_data, payload=payload,
                                 destination=path / 'assets' / f'{slot}.{ext}', seconds=units, retry=bool(revision),
                                 voice_id=project['settings']['voice'] if model_data['provider'] == 'elevenlabs' else None)
    try:
        target = attempt(name, model)
    except RemoteError as exc:
        if (not auth['fallback'] or exc.operation not in {'POST', 'rejected-submit'}
                or exc.code not in {400, 401, 402, 403, 404, 422, 429}):
            raise
        name, model = choose(cap, project['settings'], auth, name, inventory())
        target = attempt(name, model)
    return {'path': str(target.relative_to(path)), 'source_tool': name, 'provider': model['provider']}
