"""Process boundary for native OpenMontage imports and credential-free tools."""
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

TOOL_MODULES = {
    'video_compose': 'tools.video.video_compose',
    'hyperframes_compose': 'tools.video.hyperframes_compose',
}


NATIVE_MODELS = {
    'flux3_fal_image': 'tools.graphics.flux3_fal_image',
    'kling_o3_fal_video': 'tools.video.kling_o3_fal_video',
}


def registered(name, modules):
    from tools.tool_registry import ToolRegistry
    registry = ToolRegistry()
    registry.register_module(importlib.import_module(modules[name]))
    return registry.get(name)


def provider_request(req):
    import math
    from jsonschema import ValidationError
    from tools.provider_routing import filter_explicit_route
    route = req['route']
    args = req['arguments']
    model, operation = route['model'], route['operation']
    instance = registered(route['tool'], NATIVE_MODELS)
    inputs = {'model': model, 'operation': operation}
    if not filter_explicit_route(inputs, [instance]):
        raise ValueError('Ruta ausente en el catálogo de OpenMontage.')
    args_out = {'prompt': args.get('prompt', '')}
    if instance.capability == 'image_generation':
        args_out |= {'resolution': '768sq', 'output_format': 'png', 'aspect_ratio': args.get('aspect', '9:16')}
        if operation == 'edit':
            args_out['image_urls'] = [args['image']]
    else:
        seconds = math.ceil(args.get('seconds', 5))
        args_out |= {'duration': str(seconds), 'generate_audio': False}
        if operation == 'image_to_video':
            args_out['image_url'] = args['image']
        else:
            args_out['aspect_ratio'] = args.get('aspect', '9:16')
    try:
        _, _, endpoint, payload = instance.build_request(inputs | args_out)
    except ValidationError as exc:
        raise ValueError(f'Parámetro incompatible con el contrato de OpenMontage: {list(exc.path)}.') from None
    if endpoint != route['endpoint']:
        raise ValueError('La ruta retornada por OpenMontage no coincide con la autorizada.')
    return {'payload': payload}


def tool(name, inputs):
    result = registered(name, TOOL_MODULES).execute(inputs)
    if not result.success:
        raise ValueError(f'{name}: {result.error}; {json.dumps(result.data, default=str)[-3600:]}')
    return result.data or {}


def inside(path, value):
    result = (path / value).resolve()
    if not result.is_relative_to(path):
        raise ValueError('La entrada debe estar dentro del proyecto.')
    return result


def emit_artifacts(directory, artifacts):
    output = directory / 'artifacts'
    for name, value in artifacts.items():
        if name.isidentifier():
            file = output / (name + '.json')
            temporary = file.with_suffix('.tmp')
            temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')
            temporary.replace(file)


def native_assets(directory, manifest):
    return manifest | {'assets': [a | {'path': str(inside(directory, a['path']))} for a in manifest['assets']]}


def component_cuts(edit):
    """Adapt validated project cuts to the stock Remotion grammar of OpenMontage."""
    components = edit.get('metadata', {}).get('framecraft_components', {})
    if not components:
        return
    if edit.get('composition_mode') == 'atelier' or edit['render_runtime'] != 'remotion':
        raise ValueError('Los componentes stock requieren el modo templated de Remotion.')
    cuts = {cut['id']: cut for cut in edit['cuts']}
    for cut_id, component in components.items():
        if cut_id not in cuts or not isinstance(component, dict):
            raise ValueError('El componente debe referirse a un corte declarado.')
        kind = component.get('type')
        if kind == 'bar_chart':
            data = component.get('chartData')
            if (not isinstance(data, list) or not 2 <= len(data) <= 10 or
                    any(not isinstance(item.get('label'), str) or type(item.get('value')) not in {int,float}
                        for item in data)):
                raise ValueError('BarChart requiere etiquetas y valores numéricos.')
            cuts[cut_id].update(type=kind, chartData=data, title=component.get('title', ''), showValues=True)
        elif kind in {'text_card', 'hero_title'}:
            text = component.get('text')
            if not isinstance(text, str) or not 1 <= len(text) <= 200:
                raise ValueError('La tarjeta requiere texto breve.')
            cuts[cut_id].update(type=kind, text=text)
        else:
            raise ValueError('Componente stock fuera del catálogo de composición.')
        cuts[cut_id]['source'] = ''


def render(checkpoint, projects, directory, req, manifest):
    if req['stage'] != 'compose':
        raise ValueError('Solo se puede renderizar en compose.')
    def artifact(stage, name):
        row = checkpoint.read_checkpoint(projects, req['id'], stage)
        return row['artifacts'].get(name) if row else None

    edit = artifact('edit', 'edit_decisions')
    if edit['render_runtime'] != req['renderer']:
        raise ValueError('El montaje intenta cambiar el renderizador autorizado.')
    output = directory / 'renders' / 'candidate.mp4'
    # Do not allow a failed rerender to leave an approvable stale report.
    import time
    stale = [output, *(directory/'artifacts'/name for name in ('render_report.json','technical_review.json','native_review.json'))]
    if any(item.exists() for item in stale):
        history = directory/'history'/f'rerender-{time.time_ns()}'
        history.mkdir(parents=True)
        for item in stale:
            if item.exists():
                item.replace(history/item.name)
    edit = json.loads(json.dumps(edit))
    component_cuts(edit)
    audio = edit.get('metadata', {}).get('framecraft_audio')
    subtitles = edit.get('metadata', {}).get('framecraft_subtitles')
    settings = req['settings']
    if req['renderer'] == 'ffmpeg':
        edit.setdefault('metadata', {})['compose_target'] = {
            'width': settings['width'], 'height': settings['height'], 'fit': 'pad',
        }
    query = {'operation': 'render', 'output_path': str(output), 'edit_decisions': edit,
             'asset_manifest': native_assets(directory, artifact('assets', 'asset_manifest')),
             'fps': settings['fps'], 'proposal_packet': artifact('proposal', 'proposal_packet'),
             'remotion_concurrency': 2}
    if edit.get('composition_mode') != 'atelier' and req['renderer'] == 'remotion':
        edit['tailPaddingSeconds'] = 0
        if (settings['width'], settings['height']) == (1080, 1920):
            query['profile'] = 'youtube_shorts'
        elif (settings['width'], settings['height']) == (1080, 1080):
            query['profile'] = 'instagram_feed'
    if audio:
        query['audio_path'] = str(inside(directory, audio))
    if subtitles:
        query['subtitle_path'] = str(inside(directory, subtitles))
    if req['renderer'] == 'hyperframes':
        query['workspace_path'] = str(directory / 'hyperframes')
        query['quality'] = 'high'
        if audio or subtitles:
            raise ValueError('En HyperFrames coloca las pistas y los subtítulos en la composición HTML.')
    if edit.get('bespoke') and req['renderer'] == 'remotion':
        bespoke = edit['bespoke']
        for key in ('entry', 'props_path', 'public_dir'):
            if bespoke.get(key):
                bespoke[key] = str(inside(directory, bespoke[key]))
    for cut in edit['cuts']:
        source = cut.get('source')
        if source and source not in {a['id'] for a in query['asset_manifest']['assets']} and not cut.get('type'):
            cut['source'] = str(inside(directory, source))
    browser = os.environ.get('FRAMECRAFT_CHROME')
    if browser:
        query['remotion_browser_executable'] = browser
    report = tool('video_compose', query)
    if report.get('final_review'):
        emit_artifacts(directory, {'native_review': report['final_review']})
    return inspect_candidate(directory, req)


def inspect_candidate(directory, req):
    output = directory/'renders'/'candidate.mp4'
    settings = req['settings']
    metadata = ffprobe(output)
    video = next(s for s in metadata['streams'] if s['codec_type'] == 'video')
    from fractions import Fraction
    duration = float(metadata['format']['duration'])
    if (video['codec_name'] != 'h264' or not any(s['codec_type'] == 'audio' for s in metadata['streams'])
            or (video['width'], video['height']) != (settings['width'], settings['height'])
            or abs(float(Fraction(video['avg_frame_rate'])) - settings['fps']) > .05
            or abs(duration - settings['duration']) > .22):
        raise ValueError('El render no cumple el perfil esperado. '
                         f'Observado: {video["width"]}x{video["height"]}, {video["avg_frame_rate"]} FPS, '
                         f'{duration:.3f}s, {video["codec_name"]}.')
    assets = json.loads((directory/'artifacts/asset_manifest.json').read_text())['assets']
    edit = json.loads((directory/'artifacts/edit_decisions.json').read_text())
    technical = native_delivery.inspect(directory, output, metadata, duration, assets, edit)
    emit_artifacts(directory, {'technical_review': technical})
    if not technical['passed']:
        raise ValueError('Validación técnica pendiente: ' + '; '.join(technical['errors'] + technical['warnings']))
    technical['review_frames'] = native_delivery.extract_review_frames(directory, output, duration)
    emit_artifacts(directory, {'technical_review': technical})
    media = {
        'version': '1.0', 'outputs': [{'path': 'renders/candidate.mp4', 'format': 'mp4',
                                      'resolution': f'{video["width"]}x{video["height"]}',
                                      'duration_seconds': float(metadata['format']['duration'])}],
        'metadata': {'renderer': req['renderer'], 'technical_observations': metadata,
                     'candidate_sha256': checksum(output), 'framecraft_quality': technical},
    }
    emit_artifacts(directory, {'render_report': media})
    native = directory/'artifacts/native_review.json'
    return {'candidate': str(output), 'render_report': media,
            'native_review': json.loads(native.read_text()) if native.exists() else None}


def checksum(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def ffprobe(path):
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def verify_receipt(projects, req):
    import sqlite3
    import time

    token = req['receipt']
    scope = req['scope']
    import re
    marker = json.loads((projects/req['id']/'project-manifest.json').read_text())
    if marker['scope'] != scope or not re.fullmatch(r'(?:project|batch)-[a-z0-9][a-z0-9-]{0,63}', scope):
        raise ValueError('Alcance presupuestal inválido para este proyecto.')
    database = projects/'.billing'/f'{scope}.sqlite3'
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as db:
        row = db.execute('SELECT data FROM policy WHERE id=1').fetchone()
    if not row:
        raise ValueError('La autorización no consta en el ledger.')
    auth = json.loads(row[0])
    fingerprint = hashlib.sha256(json.dumps(auth, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    if (token.get('policy_digest') != fingerprint or not token['issued'] <= time.time() <= auth['expires']
            or token.get('expires') != auth['expires'] or token.get('project_id') != req['id']
            or token.get('stage') != req['stage']
            or req['pipeline'] not in auth['production']['pipelines']
            or req['renderer'] not in auth['production']['renderers']):
        raise ValueError('La autorización cambió, expiró o no cubre esta etapa.')
    return auth


def recover_delivery(checkpoint, projects, directory, project_id):
    current = checkpoint.read_checkpoint(projects, project_id, 'compose')
    if not current or current.get('status') != 'completed':
        return
    report = current['artifacts'].get('render_report', {})
    expected = report.get('metadata', {}).get('candidate_sha256')
    final = directory/'renders/final.mp4'
    candidate = directory/'renders/candidate.mp4'
    if not expected:
        raise ValueError('El checkpoint de composición no contiene el hash aprobado.')
    if final.exists():
        if checksum(final) != expected:
            raise ValueError('El vídeo final cambió después de su aprobación; reabre compose.')
    elif candidate.is_file() and expected == checksum(candidate):
        promote(candidate, final)
    else:
        raise ValueError('Falta el candidato aprobado; reabre compose.')
    # Recuperar artefactos si hubo una interrupción entre checkpoint y escritura.
    emit_artifacts(directory, current['artifacts'])
    creative = report.get('metadata', {}).get('framecraft_creative_observations')
    if creative:
        emit_artifacts(directory, {'creative_observations': creative})


def promote(candidate, target):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copyfile(candidate, temporary)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def dispatch(op, req, checkout):
    from lib import checkpoint
    from lib.paths import PROJECTS_DIR
    from lib.pipeline_loader import load_pipeline, get_stage_tools, get_stage_skill, list_pipelines
    from schemas.artifacts import validate_artifact

    if op == 'doctor':
        return {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                'pipelines': list_pipelines(), 'agent_guide': str(checkout/'AGENT_GUIDE.md'),
                'remotion': (checkout/'remotion-composer/node_modules/remotion').is_dir(),
                'hyperframes': shutil.which('hyperframes'), 'backlot': (checkout/'backlot').is_dir()}
    if op == 'models':
        return {key: registered(key, NATIVE_MODELS).get_info()['model_catalog'] for key in NATIVE_MODELS}
    if op == 'provider_request':
        return provider_request(req)
    project_id = req['id']
    name = req['pipeline']
    manifest = load_pipeline(name)
    directory = PROJECTS_DIR / project_id
    if op == 'init':
        workspace = checkpoint.init_project(project_id, title=req['title'], pipeline_type=name, series=req.get('series'), style_playbook=req.get('playbook'))
        return {'workspace': str(workspace)}
    stage = checkpoint.get_next_stage(PROJECTS_DIR, project_id, name)
    if op == 'state':
        from fastapi.testclient import TestClient
        from backlot.server import app
        with TestClient(app, base_url='http://127.0.0.1') as client:
            response = client.get(f'/api/project/{project_id}/state')
            response.raise_for_status()
            return response.json()
    if op == 'next':
        if stage in {None, 'publish'}:
            recover_delivery(checkpoint, PROJECTS_DIR, directory, project_id)
        if stage:
            skill = get_stage_skill(manifest, stage)
            row = next(s for s in manifest['stages'] if s['name'] == stage)
            return {'stage': stage, 'skill': str(checkout / 'skills' / (skill if skill.endswith('.md') else f'{skill}.md')) if skill else None,
                    'tools': sorted(get_stage_tools(manifest, stage)), 'contract': row,
                    'schema_dir': str(checkout / 'schemas/artifacts')}
        return {'stage': None}
    authorization = None
    if op in {'submit', 'approve', 'inspect', 'render', 'registry', 'tool', 'invalidate'} and req.get('stage'):
        authorization = verify_receipt(PROJECTS_DIR, req)
    if op == 'inspect':
        if stage != 'compose':
            raise ValueError('La inspección técnica del candidato pertenece a compose.')
        return inspect_candidate(directory, req)
    if op == 'render':
        return render(checkpoint, PROJECTS_DIR, directory, req, manifest)
    if op == 'registry':
        workspace = directory / 'hyperframes'
        workspace.mkdir(exist_ok=True)
        return tool('hyperframes_compose', {'operation': 'add_block', 'block_name': req['component'],
                                             'workspace_path': str(workspace)})
    if op == 'tool':
        query = req['tool']
        if query.get('name') == 'hyperframes_compose' and query.get('operation') in {'lint', 'validate', 'inspect', 'check'}:
            return tool(query['name'], {'operation': query['operation'], 'workspace_path': str(directory/'hyperframes')})
        raise ValueError('Herramienta u operación fuera de la superficie local autorizada.')
    if op == 'invalidate':
        import time
        stages = checkpoint.get_pipeline_stages(name)
        index = stages.index(req['from_stage'])
        history = directory / 'history' / f'invalidation-{time.time_ns()}'
        history.mkdir(parents=True)
        for stage_name in stages[index:]:
            path = directory / f'checkpoint_{stage_name}.json'
            cp = checkpoint.read_checkpoint(PROJECTS_DIR, project_id, stage_name)
            if not cp:
                continue
            for artifact in cp['artifacts']:
                source = directory/'artifacts'/f'{artifact}.json'
                if artifact.isidentifier() and source.exists():
                    source.replace(history/f'{stage_name}-{source.name}')
            path.replace(history / path.name)
        if 'compose' in stages[index:] or 'publish' in stages[index:]:
            bundle = directory/'production-manifest.json'
            if bundle.exists():
                bundle.replace(history/bundle.name)
        if 'compose' in stages[index:]:
            for name in ('candidate.mp4','final.mp4'):
                target = directory/'renders'/name
                if target.exists():
                    target.replace(history/target.name)
        return {'invalidated': stages[index:], 'history': str(history)}
    if op not in {'submit', 'approve'} or not stage or stage != req['stage']:
        raise ValueError('Acción fuera de la etapa activa.')
    mode = req['settings']['autonomy']
    stage_manifest = next(row for row in manifest['stages'] if row['name'] == stage)
    interactive = stage != 'publish' and (
        (mode == 'assisted' and stage in {'idea', 'proposal'}) or
        (mode == 'director' and stage_manifest.get('human_approval_default', False)))
    if op == 'approve':
        pending = checkpoint.read_checkpoint(PROJECTS_DIR, project_id, stage)
        if not interactive or not pending or pending.get('status') != 'awaiting_human':
            raise ValueError('La etapa no tiene una propuesta en espera de aprobación humana.')
        artifacts = pending['artifacts']
    else:
        artifacts = req['artifacts']
    if stage == 'publish':
        if artifacts != {'local_export': True} or not (directory/'renders/final.mp4').is_file():
            raise ValueError('Solo se admite una exportación local del MP4 revisado.')
        completed = checkpoint.read_checkpoint(PROJECTS_DIR, project_id, 'compose')
        expected = completed['artifacts']['render_report']['metadata']['candidate_sha256']
        recover_delivery(checkpoint, PROJECTS_DIR, directory, project_id)
        native_delivery.package(directory, expected, req['cost_report'])
        artifacts = {'publish_log': {'version': '1.0', 'entries': [
            {'platform': 'local', 'status': 'exported', 'timestamp': datetime.now(timezone.utc).isoformat(),
             'export_path': 'renders/final.mp4'}]}}
    if stage == 'proposal':
        approved = artifacts['proposal_packet']
        if approved['production_plan'].get('render_runtime') != req['renderer']:
            raise ValueError('El renderizador propuesto excede el alcance.')
        approved['approval'] = {'status': 'pending' if interactive and op == 'submit' else 'approved',
                                'user_notes': 'Aprobación explícita' if op == 'approve' else 'Autorización registrada en checkpoint.'}
    if stage == 'edit' and artifacts['edit_decisions']['render_runtime'] != req['renderer']:
        raise ValueError('Cambio de renderizador sin autorización inicial.')
    if stage == 'assets':
        for item in artifacts['asset_manifest']['assets']:
            if not inside(directory, item['path']).is_file():
                raise ValueError(f'Insumo no disponible: {item["id"]}.')
    rubric = artifacts.pop('creative_observations', None)
    reviewed_hash = artifacts.pop('review_candidate_sha256', None)
    if stage == 'compose':
        final = directory/'renders'/'candidate.mp4'
        if not final.is_file() or not isinstance(artifacts.get('final_review'), dict):
            raise ValueError('Se requieren el render real y la revisión audiovisual.')
        review = artifacts['final_review']
        if review.get('status') != 'pass' or review.get('issues_found'):
            raise ValueError('La revisión aún tiene pendientes.')
        if inside(directory, review['output_path']) != final.resolve():
            raise ValueError('La revisión señala un archivo distinto del candidato.')
        if op == 'approve':
            prior = artifacts['render_report']['metadata']
            reviewed_hash = prior['candidate_sha256']
            if rubric is None:
                rubric = prior['framecraft_creative_observations']
        if reviewed_hash != checksum(final):
            raise ValueError('La revisión no corresponde al hash del candidato actual.')
        dimensions = {'narrativa','hook','arte','legibilidad','ritmo','animacion','transiciones','sonido','continuidad','sincronia'}
        if (not isinstance(rubric, dict) or set(rubric) != dimensions
                or any(not isinstance(item, dict) or type(item.get('score')) is not int
                       or not authorization['min_quality'] <= item['score'] <= 5
                       or not isinstance(item.get('evidence'), str) or len(item['evidence'].strip()) < 12
                       for item in rubric.values())):
            raise ValueError('La revisión creativa necesita notas por dimensión y alcanzar el umbral autorizado.')
        observations = review.get('checks', {}).get('visual_spotcheck', {})
        artifacts['render_report'] = json.loads((directory/'artifacts/render_report.json').read_text())
        render_metadata = artifacts['render_report']['metadata']
        technical = render_metadata['framecraft_quality']
        if (render_metadata['candidate_sha256'] != reviewed_hash or
                technical['candidate_sha256'] != reviewed_hash or not technical['passed']):
            raise ValueError('El archivo cambió después de la validación técnica.')
        native_delivery.verify_review_frames(directory, observations, technical['review_frames'])
        render_metadata['framecraft_creative_observations'] = rubric
        for output in artifacts['render_report']['outputs']:
            output['path'] = 'renders/final.mp4'
    for artifact, data in artifacts.items():
        validate_artifact(artifact, data)
    waiting = interactive and op == 'submit'
    status = 'awaiting_human' if waiting else 'completed'
    path = checkpoint.write_checkpoint(PROJECTS_DIR, project_id, stage, status, artifacts,
                                       human_approval_required=interactive, human_approved=op == 'approve',
                                       delegated_approval=None if interactive else req['receipt'],
                                       cost_snapshot=req['cost'])
    emit_artifacts(directory, artifacts)
    if stage == 'compose':
        emit_artifacts(directory, {'creative_observations': rubric})
    if stage == 'compose' and not waiting:
        promote(final, directory/'renders/final.mp4')
    return {'stage': stage, 'status': status, 'checkpoint': str(path), 'next': checkpoint.get_next_stage(PROJECTS_DIR, project_id, name)}


def main():
    checkout = Path(sys.argv[1])
    sys.path.insert(0, str(checkout))
    sys.path.insert(1, str(Path(__file__).resolve().parent))
    global native_delivery
    import native_delivery
    try:
        response = dispatch(sys.argv[2], json.load(sys.stdin), checkout)
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        response = {'error': str(exc)}
    print('FRAMECRAFT_MONTAGE ' + json.dumps(response, default=str))


if __name__ == '__main__':
    main()
