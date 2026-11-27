"""Local, deterministic verification and export for the native OpenMontage route."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile


def checksum(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def inside(root, value):
    root = root.resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f'Ruta fuera del proyecto: {value}')
    return path


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def save(path, data):
    atomic_write(path, (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def ff(*args):
    result = subprocess.run(['ffmpeg', '-nostdin', '-protocol_whitelist', 'file,pipe,crypto', *map(str, args)],
                            capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
    if result.returncode:
        raise ValueError('FFmpeg: ' + result.stderr[-1200:])
    return result.stderr


def srt_intervals(path, duration):
    text = path.read_text(encoding='utf-8-sig').strip()
    pattern = re.compile(r'^(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})\s+-->\s+(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})$')
    def stamp(values):
        h, m, s, ms = map(int, values)
        if m >= 60 or s >= 60:
            raise ValueError('Timestamp SRT inválido.')
        return h*3600 + m*60 + s + ms/1000
    previous = 0.0
    cues = []
    for block in re.split(r'\r?\n\s*\r?\n', text):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isdigit() or not any(s.strip() for s in lines[2:]):
            raise ValueError('Bloque SRT incompleto.')
        match = pattern.fullmatch(lines[1].strip())
        if not match:
            raise ValueError('Intervalo SRT inválido.')
        start, end = stamp(match.groups()[:4]), stamp(match.groups()[4:])
        if start < previous-.001 or end <= start or end > duration+.02:
            raise ValueError('Subtítulos solapados o fuera de duración.')
        cues.append([start, end])
        previous = end
    if not cues:
        raise ValueError('Subtítulos vacíos.')
    return cues


def subtitle_source(root, assets, edit):
    choices = {a['id']: a['path'] for a in assets if a['type'] == 'subtitle'}
    explicit = edit.get('metadata', {}).get('framecraft_subtitles') or edit.get('subtitles', {}).get('source')
    if explicit:
        path = inside(root, choices.get(explicit, explicit))
    elif len(choices) == 1:
        path = inside(root, next(iter(choices.values())))
    elif len(choices) > 1:
        raise ValueError('Selecciona el SRT completo en edit_decisions.subtitles.source.')
    elif (root/'subtitles.srt').is_file():
        path = inside(root, 'subtitles.srt')
    else:
        return None
    if not path.is_file() or path.suffix.lower() != '.srt':
        raise ValueError('Se requiere un archivo SRT completo, local y existente.')
    return path


def intervals(log, name, duration):
    events = re.findall(rf'{name}_(start|end):\s*(-?\d+(?:\.\d+)?)', log)
    spans, start = [], None
    for edge, value in events:
        value = float(value)
        if edge == 'start':
            start = max(0., value)
        elif start is not None:
            spans.append([start, min(duration, value)])
            start = None
    if start is not None:
        spans.append([start, duration])
    return [x for x in spans if x[1] > x[0]]


def justified(spans, exceptions, kind):
    allowed = exceptions.get(kind, [])
    if not isinstance(allowed, list):
        raise ValueError('Excepciones de calidad inválidas.')
    for entry in allowed:
        if (not isinstance(entry, dict) or not isinstance(entry.get('reason'), str)
                or len(entry['reason'].strip()) < 12
                or any(type(entry.get(k)) not in (float, int) or not math.isfinite(entry[k]) for k in ('start', 'end'))
                or not 0 <= entry['start'] < entry['end']):
            raise ValueError('Cada excepción exige intervalo y justificación.')
    return [s for s in spans if not any(e['start']-.12 <= s[0] and s[1] <= e['end']+.12 for e in allowed)]


def inspect(root, video_path, metadata, duration, assets, edit):
    video = next(s for s in metadata['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in metadata['streams'] if s['codec_type'] == 'audio')
    errors, warnings = [], []
    if audio.get('codec_name') != 'aac' or video.get('sample_aspect_ratio') not in (None, '1:1'):
        errors.append('Se requiere AAC y píxel cuadrado.')
    try:
        delta = abs(float(video['duration'])-float(audio['duration']))
        offset = abs(float(video.get('start_time', 0))-float(audio.get('start_time', 0)))
        if not math.isfinite(delta) or not math.isfinite(offset) or delta > .22 or offset > .12:
            errors.append('Desfase o duración de pistas incompatible.')
    except (ValueError, KeyError, TypeError):
        delta = offset = None
        errors.append('Duraciones de pistas no verificables.')
    log = ff('-v', 'info', '-xerror', '-i', video_path, '-vf', 'blackdetect=d=0.5:pix_th=0.05,freezedetect=n=-60dB:d=3',
             '-af', 'silencedetect=n=-50dB:d=1.5,volumedetect', '-f', 'null', '-')
    peak = re.search(r'max_volume:\s*([-\d.]+) dB', log)
    peak = float(peak.group(1)) if peak else None
    if peak is None or peak <= -60 or peak >= -.05:
        errors.append('Audio ausente, silencioso o con riesgo de clipping.')
    spans = {kind: intervals(log, kind, duration) for kind in ('black', 'freeze', 'silence')}
    exceptions = edit.get('metadata', {}).get('framecraft_quality_exceptions', {})
    if not isinstance(exceptions, dict) or set(exceptions) - set(spans):
        raise ValueError('Tipos de excepciones de calidad inválidos.')
    remaining = {k: justified(v, exceptions, k) for k, v in spans.items()}
    if remaining['black']:
        errors.append('Intervalos negros no justificados.')
    for kind in ('freeze', 'silence'):
        if remaining[kind]:
            warnings.append(f'Intervalos {kind} requieren revisión y justificación: {remaining[kind]}')
    cues = None
    subtitle = subtitle_source(root, assets, edit)
    if subtitle:
        try:
            cues = srt_intervals(subtitle, duration)
        except ValueError as exc:
            errors.append(str(exc))
    elif any(a['type'] == 'narration' for a in assets):
        errors.append('Falta SRT de narración; genera timestamps reales con transcripción local.')
    return {'passed': not errors and not warnings, 'errors': errors, 'warnings': warnings,
            'peak_dbfs': peak, 'stream_delta_seconds': delta, 'stream_offset_seconds': offset,
            'intervals': spans, 'exceptions': exceptions, 'subtitle_cues': cues,
            'subtitle_source': str(subtitle.relative_to(root.resolve())) if subtitle else None,
            'subtitle_sha256': checksum(subtitle) if subtitle else None,
            'candidate_sha256': checksum(video_path)}


def package(root, expected_hash, cost):
    """Build the delivery from canonical artifacts; manifest is written last."""
    root = root.resolve()
    artifacts = root/'artifacts'
    final = inside(root, 'renders/final.mp4')
    manifest = root/'production-manifest.json'
    manifest.unlink(missing_ok=True)
    if not final.is_file() or checksum(final) != expected_hash:
        raise ValueError('El vídeo final no coincide con el hash aprobado.')
    def artifact(name, required=True):
        path = artifacts/(name+'.json')
        if not path.is_file():
            if required:
                raise ValueError('Falta artefacto canónico: '+name)
            return {}
        return read(path)
    render = artifact('render_report')
    review = artifact('final_review')
    creative = artifact('creative_observations')
    technical = render['metadata'].get('framecraft_quality')
    if not technical:
        raise ValueError('Reabre compose: el render anterior carece de la validación ampliada.')
    if (render['metadata']['candidate_sha256'] != expected_hash or not technical['passed'] or technical['candidate_sha256'] != expected_hash
            or review.get('status') != 'pass' or review.get('issues_found') or not creative):
        raise ValueError('La entrega requiere revisión técnica y creativa vigente.')
    verify_review_frames(root, review.get('checks', {}).get('visual_spotcheck', {}), technical['review_frames'])
    script = artifact('script')
    storyboard = artifact('scene_plan')
    assets = artifact('asset_manifest')['assets']
    edit = artifact('edit_decisions')
    research = artifact('research_brief', False)
    sources = research.get('sources', [])
    not_applicable = {}
    if not sources:
        not_applicable['research_sources'] = 'El pipeline no contiene un research_brief; consultar source_ref del guion y procedencia de medios.'
    brief = artifact('brief', False)
    summary = [brief[k] for k in ('hook', 'core_message', 'cta') if brief.get(k)]
    description = script['title']+'\n\n'+'\n'.join(summary or [s['text'] for s in script['sections'][:2]])
    atomic_write(root/'script.md', ('# '+script['title']+'\n\n'+'\n\n'.join(s['text'] for s in script['sections'])+'\n').encode())
    atomic_write(root/'description.txt', (description+'\n').encode())
    save(root/'storyboard.json', storyboard)
    save(root/'sources.json', {'research': sources, 'script_references': [s['source_ref'] for s in script['sections'] if s.get('source_ref')]})
    provenance = []
    for asset in assets:
        source = inside(root, asset['path'])
        if not source.is_file():
            raise ValueError('Insumo ausente: '+asset['id'])
        provenance.append(asset | {'sha256': checksum(source), 'license_status': 'declared' if asset.get('license') else 'not-declared'})
    save(root/'provenance.json', {'assets': provenance})
    save(root/'cost-report.json', cost)
    save(root/'quality-report.json', {'video_sha256': expected_hash, 'technical': technical, 'creative': creative, 'native_review': review})
    subtitle = subtitle_source(root, assets, edit)
    if subtitle:
        if (technical.get('subtitle_sha256') != checksum(subtitle) or
                technical.get('subtitle_cues') != srt_intervals(subtitle, render['outputs'][0]['duration_seconds'])):
            raise ValueError('Los subtítulos cambiaron desde la inspección.')
        if subtitle != root/'subtitles.srt':
            atomic_write(root/'subtitles.srt', subtitle.read_bytes())
    elif any(a['type'] == 'narration' for a in assets):
        raise ValueError('No se puede entregar narración sin subtítulos.')
    else:
        not_applicable['subtitles.srt'] = 'No hay narración declarada.'
    editable = ['artifacts/edit_decisions.json']
    if edit['render_runtime'] == 'hyperframes':
        editable.append('hyperframes/index.html')
    elif edit.get('bespoke'):
        editable.append(edit['bespoke']['entry'])
        if edit['bespoke'].get('props_path'):
            editable.append(edit['bespoke']['props_path'])
    for name in editable:
        if not inside(root, name).is_file():
            raise ValueError('Composición editable ausente: '+name)
    thumbnail = root/'thumbnail.png'
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        image = Path(tmp)/'thumbnail.png'
        ff('-v', 'error', '-ss', str(render['outputs'][0]['duration_seconds']*.18), '-i', final,
           '-frames:v', '1', '-threads', '1', '-update', '1', image)
        if not image.is_file():
            raise ValueError('No se pudo crear la portada.')
        atomic_write(thumbnail, image.read_bytes())
    outputs = ['renders/final.mp4', 'thumbnail.png', 'script.md', 'description.txt', 'storyboard.json',
               'sources.json', 'provenance.json', 'cost-report.json', 'quality-report.json', *editable]
    if subtitle:
        outputs.append('subtitles.srt')
    for name in ('creative-usage.json', 'native-tool-receipts.json'):
        if (artifacts/name).is_file():
            outputs.append('artifacts/'+name)
    result = {'schema': 1, 'video_sha256': expected_hash, 'renderer': edit['render_runtime'],
              'files': {name: checksum(inside(root, name)) for name in dict.fromkeys(outputs)},
              'not_applicable': not_applicable, 'editable': editable}
    save(manifest, result)
    return result


def extract_review_frames(root, video, duration):
    """Persist samples tied to the exact candidate, not to an older render."""
    digest = checksum(video)
    folder = root/'review-frames'/digest
    folder.mkdir(parents=True, exist_ok=True)
    result = []
    for i in range(6):
        seconds = duration*(i+.5)/6
        path = folder/f'{i+1:02}.png'
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            image = Path(tmp)/'frame.png'
            ff('-v', 'error', '-ss', str(seconds), '-i', video, '-frames:v', '1',
               '-threads', '1', '-update', '1', image)
            if not image.is_file():
                raise ValueError('No se pudo extraer un fotograma de revisión.')
            atomic_write(path, image.read_bytes())
        result.append({'path':str(path.relative_to(root)), 'seconds':seconds, 'sha256':checksum(path)})
    return result


def verify_review_frames(root, observations, approved):
    paths = observations.get('frame_paths', [])
    if not isinstance(paths, list) or len(set(paths)) < 4:
        raise ValueError('Se requieren cuatro fotogramas de la inspección vigente.')
    hashes = {item['path']:item['sha256'] for item in approved}
    for name in paths:
        path = inside(root, name)
        relative = str(path.relative_to(root.resolve()))
        if relative not in hashes or not path.is_file() or checksum(path) != hashes[relative]:
            raise ValueError('Fotograma ajeno o modificado después de la inspección.')
