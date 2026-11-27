"""FFmpeg processing, timed captions, and HyperFrames composition export."""
from fractions import Fraction
from html import escape
import json
import math
from pathlib import Path
import re
import shutil
import sys
import textwrap

from .core import Error, HOME, read, run, write


def ff(args, cwd=None, check=True):
    restricted = []
    for i, arg in enumerate(args):
        if arg == '-i':
            protocols = 'file,pipe,crypto' if not (i >= 2 and args[i-2:i] == ['-f', 'lavfi']) else 'file,pipe'
            restricted.extend(['-protocol_whitelist', protocols])
        restricted.append(arg)
    return run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-filter_threads', '2',
                '-filter_complex_threads', '2', *restricted], cwd=cwd, timeout=1200, check=check)


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe,crypto', '-show_streams', '-show_format', '-of', 'json', path]).stdout)


def duration(path, kind=None):
    info = probe(path)
    if kind and not any(s['codec_type'] == kind for s in info['streams']):
        raise Error(f'El recurso {Path(path).name} carece de pista {kind}.')
    seconds = float(info['format'].get('duration', 0))
    if not math.isfinite(seconds) or seconds <= 0:
        raise Error(f'Duración inválida en {Path(path).name}.')
    return seconds


def nvenc():
    command = ['-v', 'error', '-f', 'lavfi', '-i', 'color=size=128x128:duration=0.1',
               '-frames:v', '1', '-c:v', 'h264_nvenc', '-f', 'null', '-']
    return ff(command, check=False).returncode == 0


def encode(settings):
    mode = settings['encoder']
    if mode != 'cpu' and nvenc():
        return ['-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '21']
    if mode == 'nvenc':
        raise Error('NVENC no pudo codificar un fotograma de prueba.')
    return ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-threads', '4']


def hyperframes():
    local = HOME / 'hyperframes' / 'node_modules' / 'hyperframes' / 'dist' / 'cli.js'
    binary = local.parents[2] / '.bin' / ('hyperframes.cmd' if sys.platform == 'win32' else 'hyperframes')
    return str(binary) if binary.exists() else None


def whisper_python():
    candidate = HOME / 'whisper' / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
    return str(candidate) if candidate.exists() else sys.executable


def whisper_available():
    return run([whisper_python(), '-c', 'import importlib.util,sys;sys.exit(importlib.util.find_spec("faster_whisper") is None)'],
               check=False).returncode == 0


def transcribe(audio, settings):
    script = Path(__file__).parent / 'whisper_worker.py'
    result = run([whisper_python(), script, audio, settings['whisper_model'], settings['whisper_device'],
                  settings['language'].split('-')[0]], timeout=2400)
    marker = 'FRAMECRAFT_TRANSCRIPT '
    for line in reversed(result.stdout.splitlines()):
        if line.startswith(marker):
            return json.loads(line.removeprefix(marker))
    raise Error('Faster Whisper no entregó un resultado estructurado.')


def voice_fixture(path, speech):
    path.parent.mkdir(exist_ok=True, parents=True)
    speech_file = path.with_suffix('.txt')
    write(speech_file, speech)
    ff(['-v', 'error', '-f', 'lavfi', '-i', 'flite=textfile=' + speech_file.name + ':voice=slt',
        '-ar', '48000', '-ac', '2', path.name], cwd=path.parent)


def timestamp(value):
    n = max(0, round(value * 1000))
    return f'{n // 3600000:02}:{n // 60000 % 60:02}:{n // 1000 % 60:02},{n % 1000:03}'


def captions_for(speech, words, seconds):
    if words:
        cues = []
        for w in words:
            word = w['word'].strip()
            start = max(0, float(w['start']))
            end = min(seconds, float(w['end']))
            if not word or end <= start:
                continue
            if cues and (len(cues[-1][2]) + len(word) <= 34 and end - cues[-1][0] < 2.8
                         and start - cues[-1][1] < .55):
                cues[-1] = (cues[-1][0], end, cues[-1][2] + ' ' + word)
            else:
                start = max(start, cues[-1][1]) if cues else start
                if start < end:
                    cues.append((start, end, word))
        if cues:
            return cues
    lines = textwrap.wrap(speech, 35)
    step = seconds / len(lines)
    return [(i * step, (i + 1) * step, line) for i, line in enumerate(lines)]


def safe_color(value, default):
    return value if isinstance(value, str) and re.fullmatch(r'#[\dA-Fa-f]{6}', value) else default


def theme(style, brand):
    return [safe_color(brand.get(key), val) for key, val in zip(('background', 'accent', 'text'), style['palette'])]


def scene_svg(path, scene, theme_colors, width, height, index, total, background=False, font='DejaVu Sans'):
    bg, accent, ink = theme_colors
    h = int(720 * height / width)
    h = max(360, h)
    if not isinstance(font, str) or not re.fullmatch(r'[A-Za-z0-9 -]{1,50}', font):
        font = 'DejaVu Sans'
    top = int(h * .12)
    label_y = int(h * .22)
    title_size = min(69, int(h * .115))
    txt = lambda x, y, s, size, color=ink, weight=700: (
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
        f'font-family="{font},sans-serif">{escape(str(s))}</text>')
    backdrop = f'''<defs><linearGradient id="g" x2="90%" y2="100%"><stop stop-color="{bg}"/>
    <stop offset="1" stop-color="{accent}" stop-opacity=".12"/></linearGradient>
    <pattern id="grid" width="42" height="42" patternUnits="userSpaceOnUse"><path d="M42 0H0V42" fill="none" stroke="{ink}" stroke-opacity=".10"/></pattern>
    </defs><path d="M0 0H720V{h}H0Z" fill="{bg}"/><path d="M0 0H720V{h}H0Z" fill="url(#g)"/>
    <path d="M0 0H720V{h}H0Z" fill="url(#grid)"/>'''
    content = backdrop if not background else f'<rect width="720" height="{int(h*.47)}" fill="{bg}" opacity=".86"/>'
    content += f'<path d="M62 {top}h64" stroke="{accent}" stroke-width="8"/>'
    title_lines = textwrap.wrap(scene['title'], max(14, int(900 / title_size)), break_long_words=True)
    while len(title_lines) > 3:
        title_size = int(title_size * .86)
        title_lines = textwrap.wrap(scene['title'], max(14, int(910 / title_size)))
    for i, line in enumerate(title_lines):
        content += txt(60, label_y + i * int(title_size * 1.14), line, title_size)
    technique = scene['technique']
    if technique == 'chart':
        y0 = int(h * .51)
        band = max(18, int(h * .24 / len(scene['bars'])))
        top_value = max(x['value'] for x in scene['bars']) or 1
        content += txt(64, y0 - 30, scene['unit'], min(24, band), accent)
        for i, bar in enumerate(scene['bars']):
            y = y0 + i * band
            bar_width = max(1, round(bar['value'] / top_value * 315))
            t_size = min(21, int(band * .58))
            content += txt(65, y + t_size, bar['label'], t_size)
            content += f'<rect x="260" y="{y}" width="{bar_width}" height="{max(7, band-8)}" rx="5" fill="{accent}"/>'
            content += txt(270 + bar_width, y + t_size, f'{bar["value"]:g}', t_size)
    elif technique == 'diagram' and scene.get('visualization') in {'fault', 'waves'} and not background:
        # Use the authored geometry of a cross-section rather than generated geography.
        y0 = int(h * .41)
        body = [
            f'<path d="M65 52L325 52L280 221H65Z" fill="{accent}" opacity=".31"/>',
            f'<path d="M375 97H655V221H330Z" fill="{accent}" opacity=".46"/>',
            f'<path d="M65 85H316M65 122H306M65 160H295M365 131H655M353 166H655M343 198H655" stroke="{ink}" stroke-opacity=".48" stroke-width="3"/>',
            f'<path d="M357 34L302 235" stroke="{accent}" stroke-width="6" stroke-dasharray="14 7"/>',
        ]
        if scene['visualization'] == 'fault':
            body += [
                f'<path d="M103 12H285L268 2M285 12L268 22M620 45H413L430 35M413 45L430 55" fill="none" stroke="{ink}" stroke-width="5"/>',
                txt(62, 267, 'Movimiento de las placas', 29, accent),
                txt(62, 304, 'La falla trabada acumula tensión', 24, ink, 400),
            ]
        else:
            for radius, opacity in ((31, '.9'), (67, '.65'), (111, '.43'), (158, '.23')):
                body.append(f'<circle cx="336" cy="122" r="{radius}" fill="none" stroke="{accent}" opacity="{opacity}" stroke-width="5"/>')
            body += [f'<circle cx="336" cy="122" r="9" fill="{ink}"/>',
                     txt(62, 267, 'Ondas sísmicas', 29, accent),
                     txt(62, 304, 'Se propagan desde la ruptura', 24, ink, 400)]
        graph_scale = min(1, h * .34 / 310)
        content += f'<g transform="translate({360 * (1-graph_scale):.2f} {y0}) scale({graph_scale:.4f})">{"".join(body)}</g>'
    elif technique == 'diagram' and not background:
        elements = scene.get('labels') or ['']
        size = max(24, min(69, int(h * .07), int(230 / len(elements))))
        step = 570 / len(elements)
        y0 = int(h * .57)
        for i, label in enumerate(elements):
            x = int(76 + step * (i + .5))
            if i + 1 < len(elements):
                content += f'<path d="M{x} {y0}h{int(step)}" stroke="{accent}" stroke-width="5" stroke-dasharray="8 8"/>'
            content += f'<circle cx="{x}" cy="{y0}" r="{size}" fill="{bg}" stroke="{accent}" stroke-width="5"/>'
            content += f'<circle cx="{x}" cy="{y0}" r="{size//3}" fill="{accent}"/>'
            label_size = min(22, max(13, int(step / max(2, len(label)) / .68)))
            content += txt(x - len(label) * label_size * .26, y0 + size + 22, label, label_size)
    elif not background:
        y0 = int(h * .67)
        for step in range(3):
            radius = max(24, int(h * (.06 + step * .03)))
            content += f'<circle cx="470" cy="{y0}" r="{radius}" fill="none" stroke="{accent}" stroke-width="3"/>'
        content += f'<path d="M65 {y0}H650" stroke="{accent}" stroke-width="2" opacity=".6"/>'
    content += f'<rect x="61" y="{int(h*.95)}" width="598" height="3" fill="{ink}" opacity=".25"/>'
    content += f'<rect x="61" y="{int(h*.95)}" width="{round(598 * index / total)}" height="3" fill="{accent}"/>'
    write(path, f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 720 {h}" preserveAspectRatio="none">{content}</svg>')


def map_svg(path, geojson, colors, width, height):
    obj = read(geojson)
    polygons = []

    def collect(geometry):
        kind = geometry.get('type')
        if kind == 'FeatureCollection':
            for item in geometry['features']:
                collect(item)
        elif kind == 'Feature':
            collect(geometry['geometry'])
        elif kind == 'Polygon':
            polygons.append(geometry['coordinates'])
        elif kind == 'MultiPolygon':
            polygons.extend(geometry['coordinates'])

    collect(obj)
    points = [p for polygon in polygons for ring in polygon for p in ring]
    if not 3 <= len(points) <= 250000:
        raise Error('El GeoJSON necesita polígonos con un máximo de 250 000 vértices.')
    west = min(float(p[0]) for p in points)
    east = max(float(p[0]) for p in points)
    south = min(float(p[1]) for p in points)
    north = max(float(p[1]) for p in points)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise Error('El GeoJSON requiere coordenadas WGS84 válidas.')
    scale = min(width * .80 / (east - west), height * .36 / (north - south))
    cx, cy = (west + east) / 2, (south + north) / 2
    bg, accent, ink = colors
    paths = []
    for polygon in polygons:
        rings = []
        for ring in polygon:
            coords = ' '.join(f'{width / 2 + (p[0] - cx) * scale:.2f},{height * .62 - (p[1] - cy) * scale:.2f}' for p in ring)
            rings.append(f'M{coords}Z')
        paths.append(f'<path d="{" ".join(rings)}" fill="{accent}" fill-rule="evenodd" stroke="{ink}" stroke-width="2"/>')
    write(path, f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="100%" height="100%" fill="{bg}"/>{"".join(paths)}</svg>')


def render_scene(root, scene, settings, seconds, visual, overlay):
    fps, w, h = settings['fps'], settings['width'], settings['height']
    frames = round(seconds * fps)
    folder = root / 'editable-project' / scene['id']
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'scene.mp4'
    overlay_png = folder / 'overlay.png'
    overlay_svg = folder / 'overlay.svg'
    if overlay_svg.resolve() != overlay.resolve():
        shutil.copyfile(overlay, overlay_svg)
    ff(['-v', 'error', '-i', overlay_svg, '-frames:v', '1', '-update', '1', overlay_png])
    media = None
    if visual:
        source_stream = next((s for s in probe(visual)['streams'] if s['codec_type'] == 'video'), None)
        if source_stream is None:
            raise Error('El recurso visual no tiene imagen.')
        still = visual.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.svg'}
        media = folder / ('visual.png' if still else 'visual.mp4')
        ff(['-v', 'error', '-i', visual, '-frames:v', '1', '-update', '1', media] if still else [
            '-v', 'error', '-i', visual, '-map', '0:v:0', '-an', '-vf',
            f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps},'
            f'tpad=stop_mode=clone:stop_duration={seconds}', '-t', str(seconds), '-pix_fmt', 'yuv420p',
            '-c:v', 'libx264', '-threads', '4', media])
    renderer = settings['renderer']
    cli = hyperframes()
    use_hf = renderer == 'hyperframes' or (renderer == 'auto' and cli is not None and
                                            (media is None or media.suffix == '.png'))
    html_project(folder, media, overlay_png, w, h, seconds, scene.get('transition') == 'dip')
    if use_hf:
        if not cli:
            raise Error('Instala HyperFrames con install.py --hyperframes.')
        run([cli, 'render', '--output', 'scene.mp4', '--fps', str(fps)], cwd=folder, timeout=1800)
        return path, 'hyperframes'
    img = []
    filters = []
    if media is not None:
        img = ['-loop', '1'] if media.suffix == '.png' else []
        img += ['-i', media, '-loop', '1', '-i', overlay_png]
        filters.append(f'[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps}[bg]')
        filters.append('[bg][1:v]overlay=0:0[v]')
    else:
        img = ['-loop', '1', '-i', overlay_png]
        filters.append(f'[0:v]scale={w*2}:{h*2},zoompan=z=1.00+0.032*on/{max(1,frames-1)}:'
                       f'x=iw/2-iw/zoom/2:y=ih/2-ih/zoom/2:d=1:s={w}x{h}:fps={fps},setsar=1[v]')
    effect = 'null'
    if scene.get('transition') == 'dip':
        fade = min(.18, seconds / 5)
        effect = f'fade=t=in:st=0:d={fade},fade=t=out:st={seconds-fade}:d={fade}'
    filters.append('[v]' + effect + '[out]')
    ff(['-v', 'error', *img, '-filter_complex', ';'.join(filters), '-map', '[out]', '-frames:v', str(frames),
        '-an', '-pix_fmt', 'yuv420p', *encode(settings), path])
    return path, 'ffmpeg'


def html_project(folder, media, overlay, w, h, seconds, dip):
    layer = ''
    if media:
        data = f'id="visual" class="clip" data-start="0" data-duration="{seconds}" data-track-index="0"'
        layer = f'<img {data} src="{media.name}">' if media.suffix == '.png' else f'<video {data} muted src="{media.name}"></video>'
    intro = max(.05, min(.18, seconds / 5))
    animation = f'''tl.fromTo('#stage',{{opacity:0}},{{opacity:1,duration:{intro}}},0);
      tl.to('#stage',{{opacity:0,duration:{intro}}},{seconds-intro});''' if dip else ''
    html = f'''<!doctype html><html lang="es"><meta charset="utf-8">
    <style>*{{box-sizing:border-box}}body{{margin:0;background:#000}}
    #stage{{position:absolute;inset:0;width:{w}px;height:{h}px;overflow:hidden}}
    .clip{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}</style>
    <div id="stage" data-composition-id="main" data-start="0" data-duration="{seconds}" data-width="{w}" data-height="{h}">
    {layer}<img id="overlay" class="clip" src="{overlay.name}" data-start="0" data-duration="{seconds}" data-track-index="1"></div>
    <script src="gsap.min.js"></script>
    <script>window.__timelines=window.__timelines||{{}};
    const tl=gsap.timeline({{paused:true}});tl.fromTo('#overlay',{{scale:1}},{{scale:1.03,duration:{seconds},ease:'none'}},0);
    {animation}window.__timelines.main=tl;</script></html>'''
    bundled = HOME / 'hyperframes' / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js'
    if bundled.is_file():
        shutil.copyfile(bundled, folder / 'gsap.min.js')
    else:
        html = html.split('<script src="gsap.min.js">', 1)[0] + '</html>'
    write(folder / 'index.html', html)


def checks(path, settings, seconds, cues):
    info = probe(path)
    video = next((s for s in info['streams'] if s['codec_type'] == 'video'), {})
    audio = next((s for s in info['streams'] if s['codec_type'] == 'audio'), {})
    diff = abs(float(video.get('duration', 0)) - float(audio.get('duration', 0)))
    observed = {
        'resolution': [video.get('width'), video.get('height')], 'fps': str(video.get('avg_frame_rate', '0')),
        'video': video.get('codec_name'), 'audio': audio.get('codec_name'),
        'duration': float(info['format'].get('duration', 0)), 'stream_delta_seconds': diff,
    }
    errors = []
    fps = float(Fraction(observed['fps']))
    if (observed['resolution'] != [settings['width'], settings['height']] or abs(fps-settings['fps']) > .05
            or video.get('sample_aspect_ratio') not in {None, '1:1'}
            or observed['video'] != 'h264' or observed['audio'] != 'aac'):
        errors.append('Formato técnico incompatible.')
    if abs(observed['duration'] - seconds) > .16 or diff > .12:
        errors.append('Duración o sincronización contenedor/pistas incorrecta.')
    if not cues or any(end <= start or end > seconds + .005 or
                       (i > 0 and start + .001 < cues[i-1][1])
                       for i, (start, end, _) in enumerate(cues)):
        errors.append('Subtítulos vacíos, fuera del intervalo o solapados.')
    scan = ff(['-v', 'info', '-xerror', '-i', path, '-vf', 'blackdetect=d=0.25:pix_th=0.05',
               '-af', 'volumedetect', '-f', 'null', '-'], check=False)
    volume = re.search(r'max_volume:\s*([-\d.]+) dB', scan.stderr)
    observed['peak_dbfs'] = float(volume.group(1)) if volume else None
    if scan.returncode or 'black_start:' in scan.stderr:
        errors.append('Error de decodificación o fotogramas negros prolongados.')
    if not volume or not -60 < observed['peak_dbfs'] < -.05:
        errors.append('Audio ausente, silencioso o con riesgo de clipping.')
    return {'passed': not errors, 'errors': errors, 'observed': observed}
