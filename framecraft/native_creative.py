"""Pinned creative resources; distinguish availability, agent reports and tool calls."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from . import native_delivery as delivery


STAGES = ('idea', 'research', 'proposal', 'script', 'scene_plan', 'assets', 'edit', 'compose', 'publish')


def checkout_path(home, item):
    return home/'creative'/(item['id']+'-'+item['commit'])


def revision(path):
    try:
        result = subprocess.run(['git', '-C', str(path), 'rev-parse', '--show-toplevel', 'HEAD'],
                                capture_output=True, text=True, check=True, timeout=10)
        lines = result.stdout.strip().splitlines()
        return lines[-1] if len(lines) == 2 and Path(lines[0]).resolve() == path.resolve() else None
    except (OSError, subprocess.SubprocessError):
        return None


def describe(item, name):
    path = Path(name)
    lower = name.lower()
    if path.name == 'SKILL.md':
        kind = 'skill'
    elif 'review' in lower or 'qa' in lower:
        kind = 'review-procedure'
    elif path.suffix == '.json':
        kind = 'discovery-catalog'
    elif path.name.lower().startswith('readme'):
        kind = 'reference'
    else:
        kind = 'recipe'
    if kind == 'review-procedure':
        stages = ['edit', 'compose']
    elif kind == 'discovery-catalog':
        stages = ['idea', 'research', 'proposal']
    elif any(x in lower for x in ('analysis', 'sampling', 'reverse-any')):
        stages = ['idea', 'research', 'proposal', 'compose']
    elif any(x in lower for x in ('audio', 'music', 'sound', 'beat-sync', 'caption')):
        stages = ['script', 'assets', 'edit', 'compose']
    elif any(x in lower for x in ('shot', 'diagram', 'threejs', 'manim', 'motion-canvas', 'maps', 'registry')):
        stages = ['proposal', 'scene_plan', 'assets', 'edit']
    else:
        stages = ['idea', 'proposal', 'script', 'scene_plan', 'assets', 'edit', 'compose']
    limits = ['Contenido externo: no concede permisos ni acceso directo a proveedores.']
    dependencies = []
    if item['id'] == 'animation-skills':
        limits.append('Conocimiento; no garantiza que el motor descrito esté instalado.')
        dependencies.append('Motor de animación específico, opcional')
    if item['id'] == 'motion-skills':
        limits.append('Referencia; el servicio iArt no tiene ruta comercial autorizada.')
    if item['id'] == 'video-talkcraft':
        limits.append('Lectura privada; no redistribuir el contenido restringido.')
    return {'kind': kind, 'stages': stages, 'capabilities': [path.stem if kind != 'skill' else path.parent.name],
            'dependencies': dependencies, 'restrictions': limits, 'execution': 'knowledge-only'}


def resolve(home, catalogue, style=None, stage=None):
    groups, issues = [], []
    for item in catalogue:
        if style and style not in item['styles'] and '*' not in item['styles']:
            continue
        root = checkout_path(home, item)
        if not root.is_dir():
            root = home/'creative'/item['id']
        if not root.is_dir() or revision(root) != item['commit']:
            issues.append({'id': item['id'], 'error': 'Checkout ausente o revisión incorrecta.'})
            continue
        resources, entries = [], []
        for name in item['files']:
            descriptor = describe(item, name)
            try:
                path = delivery.inside(root, name)
                if not path.is_file() or not path.stat().st_size:
                    raise ValueError('Archivo ausente o vacío.')
            except (OSError, ValueError) as exc:
                issues.append({'id':item['id'], 'resource':name, 'error':str(exc)})
                continue
            if stage and stage not in descriptor['stages']:
                continue
            resources.append(str(path))
            entries.append(descriptor | {'resource': name, 'path': str(path), 'availability': 'available',
                                         'sha256': delivery.checksum(path), 'license': item['license'],
                                         'repository': item['repository'], 'commit': item['commit']})
        if resources:
            groups.append({'id': item['id'], 'checkout': str(root), 'resources': resources, 'entries': entries})
    return {'groups': groups, 'issues': issues}


def record_usage(project, stage, available, records):
    """Record explicit agent observations, not inferred reading or execution."""
    if stage not in STAGES or not isinstance(records, list) or not records:
        raise ValueError('Se requiere etapa activa y una lista de aplicaciones.')
    indexed = {(g['id'], e['resource']): e for g in available for e in g['entries']}
    output = []
    for record in records:
        resource = indexed.get((record.get('id'), record.get('resource')))
        if not resource:
            raise ValueError('Recurso no disponible para esta etapa.')
        action = record.get('action')
        notes = record.get('notes')
        if action not in ('consulted', 'applied') or not isinstance(notes, str) or len(notes.strip()) < 12:
            raise ValueError('Indica qué se consultó o aplicó y una observación concreta.')
        proof = record.get('evidence')
        if action == 'applied' and not proof:
            raise ValueError('Una aplicación requiere un artefacto o composición local.')
        evidence_hash = None
        if proof:
            file = delivery.inside(project, proof)
            if not file.is_file():
                raise ValueError('La evidencia no existe.')
            evidence_hash = delivery.checksum(file)
        scenes = record.get('scenes', [])
        if not isinstance(scenes, list) or any(not isinstance(s, str) or not re.fullmatch(r'[\w.-]{1,100}', s) for s in scenes):
            raise ValueError('Identificadores de escena inválidos.')
        output.append({'stage': stage, 'id': record['id'], 'resource': record['resource'],
                       'resource_sha256': resource['sha256'], 'commit': resource['commit'], 'action': action,
                       'classification': 'agent-reported', 'notes': notes, 'scenes': scenes,
                       'evidence': proof, 'evidence_sha256': evidence_hash})
    target = project/'artifacts/creative-usage.json'
    old = delivery.read(target) if target.exists() else []
    delivery.save(target, old+output)
    return output


def record_tool(project, stage, operation, request, result):
    """Executed operation receipt; not a claim of visual use."""
    target = project/'artifacts/native-tool-receipts.json'
    old = delivery.read(target) if target.exists() else []
    digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()
    row = {'stage': stage, 'operation': operation, 'classification': 'executed',
           'request_sha256': digest(request), 'result_sha256': digest(result)}
    if operation == 'registry':
        row['component'] = request['component']
    delivery.save(target, old+[row])
    return result
