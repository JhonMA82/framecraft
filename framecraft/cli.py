"""Frame Craft command-line surface for people and host agents."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import uuid

from . import core, media, pipeline, reference
from .core import Error, HOME, config, identifier, project_lock, project_path, read, save, validate_config
from .ledger import Ledger, money
from .providers import Provider, catalog, credentials

ROOT = Path(os.environ.get('FRAMECRAFT_RELEASE_ROOT', Path(__file__).resolve().parents[1]))


def caps(values, inventory=None):
    try:
        pairs = dict(v.split('=', 1) for v in values)
    except ValueError:
        raise Error('Especifica topes con --cap modelo=USD.') from None
    if set(pairs) - (catalog() if inventory is None else inventory).keys() or any(money(x) <= 0 for x in pairs.values()):
        raise Error('Modelo desconocido o tope no positivo.')
    return pairs


def doctor():
    ffmpeg = shutil.which('ffmpeg')
    ffprobe = shutil.which('ffprobe')
    filters = core.run(['ffmpeg', '-hide_banner', '-filters']).stdout if ffmpeg else ''
    decoders = core.run(['ffmpeg', '-hide_banner', '-decoders']).stdout if ffmpeg else ''
    encoders = core.run(['ffmpeg', '-hide_banner', '-encoders']).stdout if ffmpeg else ''
    return {'framecraft': core.VERSION, 'platform': platform.platform(), 'python': sys.version.split()[0],
            'ffmpeg': ffmpeg, 'ffprobe': ffprobe, 'ffmpeg_version': core.run(['ffmpeg', '-version']).stdout.splitlines()[0] if ffmpeg else None,
            'svg': 'librsvg' in decoders, 'subtitles': 'subtitles' in filters, 'x264': 'libx264' in encoders,
            'fixture_voice': 'flite' in filters, 'nvenc': bool(ffmpeg and media.nvenc()),
            'hyperframes': media.hyperframes(), 'faster_whisper': media.whisper_available(),
            'runtimes': {name: shutil.which(name) for name in ['omp', 'codex', 'claude', 'opencode']},
            'keys_present': {'fal': bool(os.getenv('FAL_KEY')), 'elevenlabs': bool(os.getenv('ELEVENLABS_API_KEY'))}}


def new(args):
    path = project_path(args.name or 'fc-' + uuid.uuid4().hex[:12])
    settings = config(args.channel)
    for key in ('duration', 'style', 'autonomy'):
        value = getattr(args, key)
        if value is not None:
            settings[key] = value
    if args.reference:
        ref = read(HOME / 'references' / identifier(args.reference) / 'reference-profile.json')
        settings['brand'] = {**ref.get('brand_suggestion', {}), **settings['brand']}
    validate_config(settings)
    return {'project': str(pipeline.initialize(path, args.intent, args.channel, settings)), 'id': path.name,
            'settings': pipeline.project_state(path)['settings']}


def demo(args):
    path = (Path(args.output).resolve() if args.output else project_path('demo-' + uuid.uuid4().hex[:8]))
    identifier(path.name)
    profile = config() | {'duration': 12, 'width': 480, 'height': 854, 'fps': 24,
                          'autonomy': 'automatic', 'renderer': args.renderer, 'encoder': 'cpu', 'brand': {}}
    plan = read(ROOT / 'examples' / (args.case + '.json'))
    pipeline.initialize(path, f'Fixture local: {plan["title"]}', settings=profile, fixture=True)
    save(path / 'plan.json', plan)
    with project_lock(path):
        pipeline.Production(path).execute()
    return {'project': str(path), 'candidate': str(path / 'candidate.mp4'), 'state': 'awaiting-review'}


def inspect_project(project, count):
    candidate = project / 'candidate.mp4'
    if not candidate.exists():
        candidate = project / 'final.mp4'
    folder = project / 'review-frames'
    folder.mkdir(exist_ok=True)
    seconds = media.duration(candidate, 'video')
    for i in range(count):
        at = seconds * (i+.5) / count
        media.ff(['-v', 'error', '-ss', str(at), '-i', candidate, '-frames:v', '1', '-update', '1',
                  folder / f'{i+1:02}.png'])
    return {'review_frames': str(folder), 'video': str(candidate)}


def process(args):
    project = project_path(args.project)
    method = args.command
    if method == 'status':
        return pipeline.project_state(project)
    if method == 'approve':
        pipeline.approve_plan(project)
        return {'approved': args.project}
    if method == 'estimate':
        providers = pipeline.project_state(project)['settings']['providers']
        return pipeline.estimate(project, caps(args.cap), args.provider or providers, live=args.live)
    if method == 'authorize':
        settings = pipeline.project_state(project)['settings']
        return pipeline.authorize(project, args.usd if args.usd is not None else settings['budget_usd'], caps(args.cap), args.provider or None, args.allow_fallback,
                                  False if args.no_regeneration else None)
    if method == 'inspect':
        if args.count not in range(1, 31):
            raise Error('Cantidad de fotogramas fuera de rango.')
        return inspect_project(project, args.count)
    with project_lock(project):
        if method in {'cost', 'cancel', 'reconcile'}:
            state = pipeline.project_state(project)
            ledger = pipeline.project_ledger(project, state)
            if method == 'cancel':
                row = ledger.job(args.job)
                if not row or row['project'] != project.name:
                    raise Error('Solicitud desconocida en este proyecto.')
                Provider().cancel(ledger, args.job)
                core.event(project, 'cancel', 'Cancelación solicitada al proveedor')
            if method == 'reconcile':
                row = ledger.job(args.job)
                if not row or row['project'] != project.name:
                    raise Error('Solicitud desconocida.')
                if args.rejected:
                    if row['state'] not in {'uncertain', 'submitting', 'queued', 'failed-unknown', 'rejected'}:
                        raise Error('Este estado requiere conciliación de importe.')
                    ledger.update(args.job, 'rejected', confirmed=0)
                else:
                    ledger.update(args.job, 'delivered', confirmed=money(args.confirmed))
                core.event(project, 'billing', 'Conciliación manual verificada por el operador')
            report = ledger.report(project.name)
            save(project / 'cost-report.json', report)
            return report
        if method == 'studio':
            scene = identifier(args.scene)
            if not media.hyperframes():
                raise Error('Instala HyperFrames con install.py --hyperframes.')
            subprocess.run([media.hyperframes(), 'preview', '--foreground'], cwd=project / 'editable-project' / scene,
                           env=core.native_env(), check=True)
            return {}
        if method == 'regenerate':
            production = pipeline.Production(project)
            selected = identifier(args.scene)
            scene = next((s for s in production.plan['scenes'] if s['id'] == selected), None)
            if scene is None:
                raise Error('Escena desconocida.')
            if args.voice and scene.get('audio'):
                raise Error('Para sustituir voz importada usa edit-voice.')
            if not production.fixture and not production.auth['regeneration']:
                raise Error('La autorización no admite regeneración.')
            if not args.voice and scene['technique'] in pipeline.DEMO_MEDIA:
                (project / 'editable-project' / selected / 'scene.mp4').unlink(missing_ok=True)
            key = selected + (':voice' if args.voice else ':visual')
            rev = production.project['revisions']
            rev[key] = 1 + rev.get(key, 0)
            save(project / 'project-manifest.json', production.project)
        if method == 'edit-voice':
            plan = pipeline.effective_plan(project, pipeline.project_state(project))
            selected = next((s for s in plan['scenes'] if s['id'] == args.scene), None)
            if selected is None:
                raise Error('Escena desconocida.')
            source = Path(args.file).resolve(strict=True)
            media.duration(source, 'audio')
            fname = args.scene + '-voice' + source.suffix
            shutil.copyfile(source, project / 'inputs' / fname)
            selected['audio'] = fname
            save(project / 'plan.json', plan)
        production = pipeline.Production(project)
        if method == 'review':
            production.review(read(args.report))
        else:
            if method == 'resume' and production.project['state'] in {'complete', 'awaiting-review'}:
                return production.project
            production.execute()
        return pipeline.project_state(project)


def batch(args):
    value = read(args.file)
    if not isinstance(value, list) or not 1 <= len(value) <= 25:
        raise Error('El lote requiere entre 1 y 25 objetos.')
    batch_id = identifier(args.id)
    base = project_path(batch_id).parent
    output = []
    settings = config(args.channel)
    prepared = []
    for entry in value:
        name = identifier(entry['id'])
        core.require_text(entry, 'intent', 2000)
        root = base / name
        if root.exists() or any(item[0] == root for item in prepared):
            raise Error('El lote contiene un identificador existente o repetido.')
        effective = settings | ({'duration': entry['duration']} if 'duration' in entry else {})
        if effective['style'] == 'auto':
            effective['style'] = entry.get('plan', {}).get('style') or core.route(entry['intent'])
        validate_config(effective)
        if entry.get('plan'):
            core.validate_plan(entry['plan'], effective)
        prepared.append((root, entry, effective))
    for root, entry, effective in prepared:
        pipeline.initialize(root, entry['intent'], args.channel, effective, scope='batch-' + batch_id)
        if entry.get('plan'):
            save(root / 'plan.json', entry['plan'])
        output.append(str(root))
    return {'batch': batch_id, 'projects': output, 'shared_authorization': prepared[0][0].name}


def batch_run(args):
    base = project_path(args.id).parent
    if not base.exists():
        raise Error('No hay proyectos.')
    jobs = []
    for path in sorted(base.iterdir()):
        if (path / 'project-manifest.json').exists():
            state = pipeline.project_state(path)
            if state['scope'] == 'batch-' + args.id:
                try:
                    with project_lock(path):
                        production = pipeline.Production(path)
                        if production.project['state'] not in {'complete', 'awaiting-review'}:
                            production.execute()
                    jobs.append({'id': path.name, 'state': pipeline.project_state(path)['state']})
                except (OSError, Error, ValueError, KeyError) as exc:
                    jobs.append({'id': path.name, 'state': 'blocked', 'error': str(exc)})
    if not jobs:
        raise Error('Lote desconocido.')
    return jobs


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == 'montage':
        from .montage import dispatch as montage_dispatch
        try:
            print(json.dumps(montage_dispatch(argv[1:]), ensure_ascii=False, indent=2))
            return 0
        except (Error, ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as exc:
            print(f'Frame Craft: {exc}', file=sys.stderr)
            return 2
    p = argparse.ArgumentParser(prog='framecraft', description='Frame Craft · From idea to screen.')
    p.add_argument('--version', action='version', version=core.VERSION)
    parsers = p.add_subparsers(dest='command', required=True)
    for name in ['doctor', 'models', 'styles']:
        parsers.add_parser(name)
    settings = parsers.add_parser('config')
    settings.add_argument('--file', type=Path)
    profile = parsers.add_parser('channel')
    profile.add_argument('id')
    profile.add_argument('--file', type=Path)
    create = parsers.add_parser('new')
    create.add_argument('intent')
    create.add_argument('--name')
    create.add_argument('--channel')
    create.add_argument('--reference')
    create.add_argument('--duration', type=int)
    create.add_argument('--style')
    create.add_argument('--autonomy', choices=['automatic', 'assisted', 'director'])
    fixture = parsers.add_parser('demo')
    fixture.add_argument('--case', choices=['science', 'history', 'editorial', 'story'], default='science')
    fixture.add_argument('--renderer', choices=['ffmpeg', 'hyperframes'], default='ffmpeg')
    fixture.add_argument('--output')
    policy = parsers.add_parser('policy')
    policy.add_argument('--usd')
    policy.add_argument('--cap', action='append', default=[])
    policy.add_argument('--provider', action='append', choices=['fal', 'elevenlabs'])
    policy.add_argument('--allow-fallback', action='store_true', default=None)
    for name in ['run', 'resume', 'status', 'cost', 'approve', 'estimate', 'authorize', 'regenerate',
                 'edit-voice', 'review', 'inspect', 'cancel', 'reconcile', 'studio']:
        sub = parsers.add_parser(name)
        sub.add_argument('project')
        if name in {'estimate', 'authorize'}:
            sub.add_argument('--cap', action='append', default=[])
            sub.add_argument('--provider', action='append', choices=['fal', 'elevenlabs'])
        if name == 'estimate':
            sub.add_argument('--live', action='store_true', help='Consulta tarifas sin generar recursos.')
        if name == 'authorize':
            sub.add_argument('--usd')
            sub.add_argument('--allow-fallback', action='store_true', default=None)
            sub.add_argument('--no-regeneration', action='store_true')
        if name in {'regenerate', 'edit-voice', 'studio'}:
            sub.add_argument('scene')
        if name == 'regenerate':
            sub.add_argument('--voice', action='store_true')
        if name == 'edit-voice':
            sub.add_argument('file')
        if name == 'review':
            sub.add_argument('report')
        if name == 'inspect':
            sub.add_argument('--count', type=int, default=8)
        if name in {'cancel', 'reconcile'}:
            sub.add_argument('job')
        if name == 'reconcile':
            group = sub.add_mutually_exclusive_group(required=True)
            group.add_argument('--confirmed')
            group.add_argument('--rejected', action='store_true')
    queued = parsers.add_parser('batch')
    queued.add_argument('id')
    queued.add_argument('file')
    queued.add_argument('--channel')
    parsers.add_parser('batch-run').add_argument('id')
    ref = parsers.add_parser('reference')
    ref.add_argument('file', type=Path)
    ref.add_argument('id')
    whisper = parsers.add_parser('transcribe')
    whisper.add_argument('file', type=Path)
    whisper.add_argument('--device', default='auto', choices=['auto', 'cpu', 'cuda'])
    price = parsers.add_parser('prices')
    price.add_argument('model', choices=list(catalog()))
    price.add_argument('--seconds', type=int, default=5)
    price.add_argument('--text', default='Una prueba breve de narración en español.')
    args = p.parse_args(argv)
    try:
        result = dispatch(args)
        if result is not None:
            data = json.dumps(result, ensure_ascii=False, indent=2)
            print(data, flush=True)
            if args.command == 'doctor' and not all(result[x] for x in ('ffmpeg', 'ffprobe', 'svg', 'subtitles', 'x264')):
                return 2
        return 0
    except (Error, OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f'Frame Craft: {exc}', file=sys.stderr)
        return 2


def dispatch(args):
    match args.command:
        case 'new':
            return new(args)
        case 'demo':
            return demo(args)
        case 'doctor':
            return doctor()
        case 'models':
            return catalog()
        case 'styles':
            return core.styles()
        case 'batch':
            return batch(args)
        case 'batch-run':
            return batch_run(args)
        case 'reference':
            return reference.analyze(args.file.resolve(strict=True), HOME / 'references' / identifier(args.id))
        case 'transcribe':
            return media.transcribe(args.file.resolve(strict=True), config() | {'whisper_device': args.device})
        case 'policy':
            c = config()
            ledger = Ledger(project_path('standing').parent / '.billing' / 'standing.sqlite3')
            if args.usd is not None:
                ledger.bind_policy(pipeline.build_authorization(c, args.usd, caps(args.cap), args.provider,
                                                                args.allow_fallback))
            return {'authorization': ledger.policy(), 'cost': ledger.report()}
        case 'prices':
            model = catalog()[args.model]
            if model['units'] == 'manual':
                raise Error('Esta operación requiere un tope verificado por el operador.')
            price, source = Provider().price(args.model, model, {'text': args.text}, args.seconds, 0)
            return {'model': args.model, 'estimated_usd': price / 1e6, 'source': source}
        case 'config' | 'channel':
            is_channel = args.command == 'channel'
            path = HOME / 'channels' / (identifier(args.id) + '.json') if is_channel else HOME / 'config.json'
            if args.file:
                value = read(args.file)
                if not isinstance(value, dict) or 'schema' in value or set(value) - core.DEFAULT.keys():
                    raise Error('Opciones desconocidas en el perfil.')
                if is_channel and 'projects' in value:
                    raise Error('projects requiere configuración global.')
                effective = config() | (read(path) if is_channel and path.exists() else {}) | value
                validate_config(effective)
                current = read(path) if path.is_file() else {}
                save(path, current | value)
            return config(args.id if is_channel else None)
        case _:
            return process(args)


if __name__ == '__main__':
    raise SystemExit(main())
