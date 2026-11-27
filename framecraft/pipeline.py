"""Production checkpoints and export. Creative planning is supplied by the host agent."""
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shutil
import time

from . import media
from .core import (Error, config, digest, event, file_hash, identifier, local_path, project_lock, read, route,
                   save, styles, validate_plan, write)
from .ledger import Ledger, money
from .providers import Provider, RemoteError, catalog, choose, credentials, data_uri, input_for

DEMO_MEDIA = ('title', 'diagram', 'chart', 'map', 'external')
CATEGORIES = {'image': ('image',), 'image-video': ('image', 'image-video'), 'video': ('video',),
              'avatar': ('image', 'avatar')}


def initialize(path, intent, channel=None, settings=None, fixture=False, scope=None):
    settings = settings or config(channel)
    if settings['style'] == 'auto':
        settings['style'] = route(intent)
    if not scope and not fixture:
        standing = path.parent / '.billing' / 'standing.sqlite3'
        policy = Ledger(standing).policy() if standing.exists() else None
        if policy and policy['expires'] >= time.time() and policy['budget']:
            scope = 'standing'
    path.mkdir(parents=True, exist_ok=False)
    (path / 'inputs').mkdir()
    (path / 'assets').mkdir()
    (path / 'editable-project').mkdir()
    save(path / 'project-manifest.json', {
        'schema': 1, 'id': path.name, 'intent': intent, 'channel': channel, 'settings': settings,
        'state': 'planning', 'checkpoint': 'intent', 'fixture': fixture, 'scope': scope or 'project-' + path.name,
        'revisions': {}, 'updated': time.time(),
    })
    event(path, 'intent', 'Producción creada')
    return path


def transition(path, project, state, checkpoint, details=None):
    project.update(state=state, checkpoint=checkpoint, updated=time.time())
    if details:
        project.update(details=details)
    else:
        project.pop('details', None)
    save(path / 'project-manifest.json', project)
    event(path, checkpoint, state)


def project_state(path):
    return read(path / 'project-manifest.json')


def effective_plan(path, project):
    return validate_plan(read(path / 'plan.json'), project['settings'], path)


def artistic_token(plan, settings, creative):
    return digest([plan, settings]) if creative else digest([plan['style'] if 'style' in plan else settings['style'],
                                                              plan['title'], plan['hook'], plan['direction']])


def approve_plan(path):
    with project_lock(path):
        project = project_state(path)
        plan = effective_plan(path, project)
        creative = project['settings']['autonomy'] == 'director'
        save(path / 'creative-approval.json', {'hash': artistic_token(plan, project['settings'], creative), 'at': time.time()})


def authorize(path, budget, caps, providers=None, fallback=None, regeneration=None,
              hours=None, retry_reserve_pct=None, quality=None):
    with project_lock(path):
        project = project_state(path)
        settings = project['settings']
        ledger = project_ledger(path, project)
        if project['scope'] == 'standing':
            raise Error('Este proyecto usa la autorización compartida. Actualízala con framecraft policy.')
        auth = build_authorization(settings, budget, caps, providers, fallback, regeneration,
                                   hours, retry_reserve_pct, quality)
        ledger.bind_policy(auth)
        event(path, 'authorization', 'Autorización presupuestal registrada')
        return auth


def build_authorization(settings, budget, caps, providers=None, fallback=None, regeneration=None,
                        hours=None, retry_reserve_pct=None, quality=None, inventory=None):
    models = catalog() if inventory is None else inventory
    limits = {k: money(v) for k, v in caps.items()}
    providers = settings['providers'] if providers is None else providers
    if not set(providers) <= set(settings['providers']):
        raise Error('Proveedor fuera de la configuración efectiva.')
    if (set(limits) - models.keys() or any(models[k]['provider'] not in providers for k in limits)
            or any(v <= 0 for v in limits.values())):
        raise Error('Modelos o límites inválidos para la autorización.')
    budget = money(budget)
    if any(limit > budget for limit in limits.values()):
        raise Error('Un máximo por operación rebasa el presupuesto.')
    return {
        'budget': budget, 'models': limits, 'providers': providers,
        'reserve_pct': settings['retry_reserve_pct'] if retry_reserve_pct is None else retry_reserve_pct,
        'regeneration': settings['regeneration'] if regeneration is None else regeneration,
        'fallback': settings['fallback'] if fallback is None else fallback,
        'min_quality': settings['min_quality'] if quality is None else quality,
        'expires': time.time() + 3600 * (settings['authorization_hours'] if hours is None else hours),
    }


def scope_path(path, project):
    scope = project['scope']
    if scope != 'standing':
        identifier(scope.removeprefix('project-').removeprefix('batch-'))
    return path.parent / '.billing' / (scope + '.json')


def project_ledger(path, project):
    return Ledger(scope_path(path, project).with_suffix('.sqlite3'))


def authorization(path, project):
    stored = project_ledger(path, project).policy()
    auth = stored or {
        'providers': [], 'models': {}, 'budget': 0, 'reserve_pct': 0, 'expires': float('inf'),
        'fallback': False, 'regeneration': False, 'min_quality': project['settings']['min_quality'],
    }
    return auth


def operations(plan):
    operations = []
    for scene in plan['scenes']:
        sid = scene['id']
        if not scene.get('audio'):
            operations.append((sid, 'tts'))
        operations.extend((sid, cap) for cap in CATEGORIES.get(scene['technique'], ()))
        for field, cap in [('sfx', 'sfx'), ('edit_prompt', 'image-edit'), ('upscale', 'upscale'), ('lip_sync', 'lip-sync')]:
            if scene.get(field):
                operations.append((sid, cap))
    if plan.get('music'):
        operations.append(('production', 'music'))
    return operations


def estimate(path, caps, providers, live=False):
    project = project_state(path)
    plan = effective_plan(path, project)
    settings = project['settings']
    if project['fixture']:
        return {'jobs': [], 'initial_max_usd': 0, 'retry_reserve_pct': settings['retry_reserve_pct'], 'currency': 'USD'}
    allowed = {'providers': providers, 'models': {k: money(v) for k, v in caps.items()}}
    choices = []
    by_id = {scene['id']: scene for scene in plan['scenes']}
    metadata = Provider()
    for scene, capability in operations(plan):
        name, model = choose(capability, settings, allowed)
        ceiling = allowed['models'][name]
        item = {'scene': scene, 'capability': capability, 'provider': model['provider'], 'model': name,
                'maximum_micro_usd': ceiling}
        if live:
            shot = by_id.get(scene, {})
            seconds = {'image-video': 10, 'video': 10, 'music': min(settings['duration'], 190),
                       'avatar': settings['duration'] * 2, 'lip-sync': 10,
                       'sfx': min(settings['duration'], 30)}.get(capability, 1)
            amount, basis = metadata.price(name, model, {'text': shot.get('spoken_text') or shot.get('speech', '')},
                                          seconds, ceiling)
            item.update(estimated_micro_usd=amount, estimate_basis=basis, exceeds_cap=amount > ceiling)
        choices.append(item)
    report = {'jobs': choices, 'initial_max_usd': sum(x['maximum_micro_usd'] for x in choices) / 1e6,
              'retry_reserve_pct': settings['retry_reserve_pct'], 'currency': 'USD'}
    if live:
        report['conservative_estimate_usd'] = sum(x['estimated_micro_usd'] for x in choices) / 1e6
    return report


class Production:
    def __init__(self, path, provider=None):
        self.path = path
        self.project = project_state(path)
        self.settings = self.project['settings']
        self.plan = effective_plan(path, self.project)
        self.provider = provider or Provider()
        self.ledger = project_ledger(path, self.project)
        self.auth = authorization(path, self.project)
        self.style = styles()[self.plan.get('style', self.settings['style'])]
        self.fixture = self.project['fixture']
        self.captions_source = {}
        self.renderers = {}
        self.fallbacks = []

    def gate(self):
        mode = self.settings['autonomy']
        if mode != 'automatic':
            approval = self.path / 'creative-approval.json'
            if not approval.is_file() or read(approval).get('hash') != artistic_token(self.plan, self.settings, mode == 'director'):
                raise Error('La producción requiere aprobación creativa vigente.')
        if self.fixture:
            if any(s['technique'] not in DEMO_MEDIA for s in self.plan['scenes']):
                raise Error('La producción de prueba admite medios locales y animación programática.')
            return
        if operations(self.plan) and not self.auth['budget']:
            raise Error('Se requiere autorización presupuestal antes de generar recursos.')
        for capability in {cap for _, cap in operations(self.plan)}:
            self.active_choice(capability)

    def active_choice(self, capability):
        selected, model = choose(capability, self.settings, self.auth)
        try:
            credentials(model['provider'])
        except Error:
            if not self.auth['fallback']:
                raise
            name, alternative = choose(capability, self.settings, self.auth, selected)
            credentials(alternative['provider'])
            return name, alternative, selected
        return selected, model, None

    def stage(self, checkpoint, state='running'):
        transition(self.path, self.project, state, checkpoint)

    def generate(self, scene, cap, **kwargs):
        if self.fixture:
            raise Error('El modo de prueba bloquea las solicitudes a proveedores.')
        selected, model, skipped = self.active_choice(cap)
        if skipped:
            self.fallbacks.append({'scene': scene, 'from': skipped, 'to': selected})
            event(self.path, 'fallback', f'{scene}: {skipped} → {selected} por credenciales ausentes')
        seconds = kwargs.get('seconds', 5)
        revisions = self.project['revisions']
        revision = revisions.get(scene + (':voice' if cap == 'tts' else ':visual'), 0)
        def apply(name, model, retry):
            aspect = Fraction(self.settings['width'], self.settings['height'])
            voice = self.settings['voice']
            payload = input_for(cap, model, voice=voice, language=self.settings['language'],
                                aspect=f'{aspect.numerator}:{aspect.denominator}', **kwargs)
            ext = '.mp3' if cap in {'tts', 'sfx'} else '.wav' if cap == 'music' else '.png' if cap in {
                'image', 'image-edit', 'upscale'} else '.mp4'
            if cap in {'image-video', 'video'}:
                quantity = int(payload['duration'])
            elif cap in {'music', 'sfx'}:
                quantity = payload.get('seconds_total', payload.get('duration_seconds'))
            else:
                quantity = seconds
            return self.provider.generate(
                ledger=self.ledger, auth=self.auth, project=self.path.name,
                slot=f'{scene}:{cap}:{revision}', name=name, model=model, payload=payload,
                destination=self.path / 'assets' / scene / (cap + ext), seconds=quantity, retry=retry,
                voice_id=voice if model['provider'] == 'elevenlabs' else None)
        try:
            return apply(selected, model, bool(revision))
        except RemoteError as err:
            # Only definite submit rejection may use fallback. Resume never duplicates a queued job.
            if not self.auth['fallback'] or err.code not in {400, 401, 402, 403, 404, 422, 429}:
                raise
            if err.operation not in {'POST', 'rejected-submit'}:
                raise
            alternative, new_model = choose(cap, self.settings, self.auth, selected)
            if new_model['provider'] not in self.settings['providers']:
                raise Error('Proveedor alternativo excluido por el perfil de canal.')
            self.fallbacks.append({'scene': scene, 'from': selected, 'to': alternative})
            event(self.path, 'fallback', f'{scene}: {selected} → {alternative}')
            return apply(alternative, new_model, bool(revision))

    def audio(self, scene):
        sid = scene['id']
        speech = scene.get('spoken_text') or scene['speech']
        if scene.get('audio'):
            return local_path(self.path / 'inputs', scene['audio'])
        if self.fixture:
            target = self.path / 'assets' / sid / 'fixture.wav'
            stamp = target.with_suffix('.json')
            revision = self.project['revisions'].get(sid + ':voice', 0)
            key = digest([speech, revision])
            if not target.is_file() or not stamp.is_file() or read(stamp).get('key') != key:
                media.voice_fixture(target, speech)
                save(stamp, {'key': key, 'license': 'Voz sintética local Flite, evidencia de prueba'})
            return target
        return self.generate(sid, 'tts', text=speech)

    def visual(self, scene, audio, seconds, colors):
        sid, technique = scene['id'], scene['technique']
        if technique == 'map':
            svg = self.path / 'assets' / sid / 'map.svg'
            media.map_svg(svg, local_path(self.path / 'inputs', scene['media']), colors,
                          self.settings['width'], self.settings['height'])
            return svg
        if technique == 'external':
            return local_path(self.path / 'inputs', scene['media'])
        if technique in DEMO_MEDIA:
            return None
        if technique == 'video':
            return self.generate(sid, 'video', prompt=scene['prompt'], seconds=seconds)
        image = self.generate(sid, 'image', prompt=scene['prompt'])
        if scene.get('edit_prompt'):
            image = self.generate(sid, 'image-edit', prompt=scene['edit_prompt'], image=data_uri(image, 'image/png'))
        if scene.get('upscale'):
            image = self.generate(sid, 'upscale', image=data_uri(image, 'image/png'))
        if technique == 'avatar':
            return self.generate(sid, 'avatar', image=data_uri(image, 'image/png'),
                                 audio=data_uri(audio, 'audio/wav' if audio.suffix.lower() == '.wav' else 'audio/mpeg'), seconds=media.duration(audio, 'audio'))
        if technique == 'image-video':
            clip = self.generate(sid, 'image-video', prompt=scene.get('motion_prompt', scene['prompt']),
                                 image=data_uri(image, 'image/png'), seconds=seconds)
            if scene.get('lip_sync'):
                return self.generate(sid, 'lip-sync', video=data_uri(clip, 'video/mp4'),
                                     audio=data_uri(audio, 'audio/wav' if audio.suffix.lower() == '.wav' else 'audio/mpeg'), seconds=media.duration(clip, 'video'))
            return clip
        return image

    def synchronize(self, scenes, assets):
        width, height, fps = (self.settings[k] for k in ('width', 'height', 'fps'))
        requested = self.settings['duration']
        lengths = [media.duration(p, 'audio') for p in assets]
        if sum(lengths) > requested * 2.0 or sum(lengths) < requested * .45:
            raise Error(f'Narración de {sum(lengths):.1f} s incompatible con objetivo de {requested} s. Ajusta el guion.')
        words = []
        times = []
        timeline = []
        position = 0
        colors = media.theme(self.style, self.settings['brand'])
        for i, (scene, audio, natural) in enumerate(zip(scenes, assets, lengths)):
            sid = scene['id']
            folder = self.path / 'assets' / sid
            folder.mkdir(parents=True, exist_ok=True)
            end = round(sum(lengths[:i+1]) / sum(lengths) * requested * fps)
            frames = end - position
            if frames < fps // 3:
                raise Error(f'La escena {sid} es demasiado breve.')
            at = position / fps
            length = frames / fps
            position = end
            voice = folder / 'timed.wav'
            ratio = natural / max(length - min(.1, length * .05), .1)
            filters = []
            while ratio < .5:
                filters.append('atempo=.5')
                ratio *= 2
            while ratio > 2:
                filters.append('atempo=2')
                ratio /= 2
            filters += [f'atempo={ratio:.8f}', 'apad', 'loudnorm=I=-17:TP=-2:LRA=9']
            marker = folder / 'sync.json'
            sync_key = digest([file_hash(audio), frames, fps, self.settings['transcription'], self.settings['language'],
                               self.settings['whisper_model'], self.settings['whisper_device'], scene["speech"], scene.get("captions"), self.fixture])
            cached = marker.is_file() and voice.is_file() and read(marker).get('key') == sync_key
            if cached:
                cached_data = read(marker)
                cues = cached_data['cues']
                self.captions_source[sid] = cached_data['source']
            else:
                media.ff(['-v', 'error', '-i', audio, '-af', ','.join(filters),
                          '-t', f'{length:.8f}', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', voice])
                source = 'scene-audio-window'
                mode = self.settings['transcription']
                transcription = None
                if not self.fixture and (mode == 'whisper' or mode == 'auto' and media.whisper_available()):
                    try:
                        transcription = media.transcribe(voice, self.settings)
                    except Error:
                        if self.settings['whisper_device'] == 'auto':
                            try:
                                transcription = media.transcribe(voice, self.settings | {'whisper_device': 'cpu'})
                            except Error:
                                if mode == 'whisper':
                                    raise
                        elif mode == 'whisper':
                            raise
                    if transcription and transcription['words']:
                        source = 'faster-whisper:' + transcription['device']
                    elif mode == 'whisper':
                        raise Error(f'Whisper no obtuvo palabras de la escena {sid}.')
                overrides = scene.get('captions')
                if overrides is not None:
                    cues = [(float(x['start']), float(x['end']), str(x['text'])) for x in overrides]
                    source = 'manual'
                else:
                    cues = media.captions_for(scene['speech'], transcription['words'] if transcription else None, length)
                save(marker, {'key': sync_key, 'source': source, 'cues': cues})
                self.captions_source[sid] = source
            if any(begin < 0 or begin >= finish or finish > length + .001 for begin, finish, _ in cues):
                raise Error(f'Subtítulos fuera de la escena {sid}.')
            words.extend((begin + at, finish + at, line) for begin, finish, line in cues)
            times.append(voice)
            visual = self.visual(scene, audio, length, colors)
            overlay = folder / 'overlay.svg'
            media.scene_svg(overlay, scene, colors, width, height, i+1, len(scenes), bool(visual), self.settings['brand'].get('font', 'DejaVu Sans'))
            cache_key = digest([file_hash(overlay), file_hash(visual) if visual else None, frames, fps,
                                width, height, scene.get('transition'), self.settings['renderer'], self.settings['encoder'],
                                bool(media.hyperframes())])
            marker = folder / 'render.json'
            clip = self.path / 'editable-project' / sid / 'scene.mp4'
            if marker.is_file() and clip.is_file() and read(marker).get('key') == cache_key:
                renderer = read(marker)['renderer']
            else:
                clip, renderer = media.render_scene(self.path, scene, self.settings, length, visual, overlay)
                save(marker, {'key': cache_key, 'renderer': renderer})
            self.renderers[sid] = renderer
            sfx = None
            if scene.get('sfx_file'):
                sfx = local_path(self.path / 'inputs', scene['sfx_file'])
                media.duration(sfx, 'audio')
            elif scene.get('sfx') and not self.fixture:
                sfx = self.generate(sid, 'sfx', prompt=scene['sfx'], seconds=length)
            timeline.append({'id': sid, 'start': at, 'end': end / fps, 'clip': clip, 'sfx': sfx})
        return words, times, timeline

    def compose(self, cues, voices, timeline):
        root = self.path
        duration = self.settings['duration']
        w, h = self.settings['width'], self.settings['height']
        write(root / 'subtitles.srt', '\n\n'.join(
            f'{i}\n{media.timestamp(s)} --> {media.timestamp(e)}\n{t}'
            for i, (s, e, t) in enumerate(cues, 1)) + '\n')
        write(root / 'video.concat', '\n'.join(f"file 'editable-project/{x['id']}/scene.mp4'" for x in timeline))
        write(root / 'voice.concat', '\n'.join(f"file 'assets/{x['id']}/timed.wav'" for x in timeline))
        inputs = ['-f', 'concat', '-safe', '1', '-i', 'video.concat', '-f', 'concat', '-safe', '1', '-i', 'voice.concat']
        filters = ['[1:a]asetpts=PTS-STARTPTS[vocals]']
        mix = ['[vocals]']
        index = 2
        music = self.plan.get('music')
        local_music = self.plan.get('music_file')
        if music or local_music:
            if local_music:
                dst = local_path(root / 'inputs', local_music)
                media.duration(dst, 'audio')
            elif self.fixture:
                dst = root / 'assets' / 'fixture-music.wav'
                if not dst.exists():
                    media.ff(['-v', 'error', '-f', 'lavfi', '-i', 'sine=f=146.83:d=4', dst])
            else:
                dst = self.generate('production', 'music', prompt=music, seconds=duration)
            inputs += ['-stream_loop', '-1', '-i', dst]
            filters.append(f'[{index}:a]atrim=duration={duration},asetpts=PTS-STARTPTS,volume=.11[music]')
            mix.append('[music]')
            index += 1
        for item in timeline:
            if item['sfx']:
                inputs += ['-i', item['sfx']]
                filters.append(f'[{index}:a]atrim=duration={item["end"] - item["start"]},'
                               f'volume=.18,adelay={round(item["start"]*1000)}:all=1[sfx{index}]')
                mix.append(f'[sfx{index}]')
                index += 1
        filters.append(''.join(mix) + f'amix=inputs={len(mix)}:duration=first:normalize=0,'
                       'alimiter=limit=.82:level=0:latency=1[a]')
        font_size = round(11 * min(1.30, w / h / .5625))
        font = self.settings['brand'].get('font', 'DejaVu Sans')
        if not isinstance(font, str) or not all(c.isascii() and (c.isalnum() or c in ' -') for c in font):
            font = 'DejaVu Sans'
        vf = (f"subtitles=subtitles.srt:force_style='FontName={font},BorderStyle=1,"
              f"FontSize={font_size},Outline=1.4,Shadow=0.5,MarginV=23,MarginL=16,MarginR=16',setsar=1")
        media.ff(['-v', 'error', *inputs, '-filter_complex', ';'.join(filters), '-vf', vf, '-map', '0:v:0',
                  '-map', '[a]', '-r', str(self.settings['fps']), '-t', str(duration), '-pix_fmt', 'yuv420p',
                  *media.encode(self.settings), '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart',
                  'candidate.mp4'], cwd=root)
        return root / 'candidate.mp4'

    def export_metadata(self, timeline):
        root = self.path
        save(root / 'storyboard.json', [{k: v for k, v in scene.items()} |
             {'start': item['start'], 'end': item['end'], 'renderer': self.renderers[scene['id']]}
             for scene, item in zip(self.plan['scenes'], timeline)])
        write(root / 'script.md', '# ' + self.plan['title'] + '\n\n' + '\n\n'.join(
            f'## {s["title"]}\n\n{s["speech"]}' for s in self.plan['scenes']) + '\n')
        write(root / 'description.txt', self.plan['description'] + '\n')
        save(root / 'sources.json', self.plan.get('sources', []))
        save(root / 'assets' / 'provenance.json', {
            'fixture': self.fixture, 'input_media': [{k: s[k] for k in ('id', 'media', 'license') if k in s}
                                                      for s in self.plan['scenes'] if s.get('media')],
            'input_audio': [{'scene': s['id'], 'file': s['sfx_file'], 'license': s['sfx_license']}
                            for s in self.plan['scenes'] if s.get('sfx_file')] +
                           [{'scene': s['id'], 'file': s['audio'], 'license': s.get('audio_license', 'aportado por el operador')}
                            for s in self.plan['scenes'] if s.get('audio')] +
                           ([{'file': self.plan['music_file'], 'license': self.plan['music_license']}]
                            if self.plan.get('music_file') else []),
            'provider_artifacts': [{'file': str(p.relative_to(root)), **read(p)} for p in (root / 'assets').rglob('*.json')
                                    if p.name.endswith(('.png.json', '.mp4.json', '.wav.json', '.mp3.json'))],
        })
        save(root / 'editable-project' / 'timeline.json', [{**item, 'clip': str(item['clip'].relative_to(root)),
             'sfx': str(item['sfx'].relative_to(root)) if item['sfx'] else None} for item in timeline])

    def execute(self):
        try:
            self.gate()
            self.stage('planning')
            for target in ('final.mp4', 'candidate.mp4'):
                if (self.path / target).exists():
                    os.replace(self.path / target, self.path / ('previous-' + target))
            self.stage('narration')
            scenes = self.plan['scenes']
            assets = [self.audio(scene) for scene in scenes]
            self.stage('assets-and-synchronization')
            cues, voices, timeline = self.synchronize(scenes, assets)
            self.stage('composition')
            candidate = self.compose(cues, voices, timeline)
            self.stage('technical-review')
            technical = media.checks(candidate, self.settings, self.settings['duration'], cues)
            quality = {'technical': technical, 'creative': {'status': 'pending'},
                       'caption_timing': self.captions_source, 'fixture': self.fixture,
                       'fallbacks': self.fallbacks}
            save(self.path / 'quality-report.json', quality)
            if not technical['passed']:
                raise Error('Validación técnica fallida. Consulta quality-report.json.')
            self.export_metadata(timeline)
            media.ff(['-v', 'error', '-ss', str(self.settings['duration'] * .18), '-i', candidate,
                      '-frames:v', '1', '-update', '1', self.path / 'thumbnail.png'])
            self.stage('creative-review', 'awaiting-review')
        except (Error, OSError, ValueError, KeyError) as exc:
            transition(self.path, self.project, 'blocked', self.project['checkpoint'], {'error': str(exc)})
            raise
        finally:
            save(self.path / 'cost-report.json', self.ledger.report(self.path.name))

    def review(self, review):
        if self.project['state'] != 'awaiting-review':
            raise Error('Solo una producción renderizada puede entrar a revisión.')
        dimensions = {'clarity', 'hook', 'continuity', 'composition', 'legibility', 'pace', 'transitions', 'sound',
                      'character_consistency', 'style'}
        scores = review.get('scores', {})
        if (not isinstance(scores, dict) or set(scores) != dimensions
                or any(type(value) is not int or value not in range(1, 6) for value in scores.values())
                or not isinstance(review.get('notes'), str) or not review['notes'].strip()
                or not isinstance(review.get('critical'), list)
                or not isinstance(review.get('reviewer'), str) or not review['reviewer'].strip()):
            raise Error('Revisión incompleta. Consulta el contrato de revisión.')
        report = read(self.path / 'quality-report.json')
        passed = (report['technical']['passed'] and not review['critical'] and
                  min(scores.values()) >= max(self.auth['min_quality'], self.settings['min_quality']))
        report['creative'] = review | {'status': 'passed' if passed else 'changes-required'}
        save(self.path / 'quality-report.json', report)
        if passed:
            candidate = self.path / 'candidate.mp4'
            final = self.path / 'final.mp4'
            if candidate.is_file():
                os.replace(candidate, final)
            elif not final.is_file():
                raise Error('Falta el vídeo revisado. Ejecuta run para reconstruirlo.')
            self.stage('export', 'complete')
        else:
            self.stage('creative-review', 'changes-required')
            raise Error('Revisión creativa pendiente de correcciones específicas.')
