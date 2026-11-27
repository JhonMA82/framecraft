"""Local measurements and an editable reference profile for the host agent."""
from collections import Counter
from pathlib import Path
import re
import subprocess

from . import media
from .core import Error, file_hash, native_env, save


def analyze(source: Path, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    metadata = media.probe(source)
    video = next((s for s in metadata['streams'] if s['codec_type'] == 'video'), None)
    if not video:
        raise Error('La referencia debe tener pista de vídeo.')
    length = media.duration(source, 'video')
    interval = max(.2, length / 12)
    media.ff(['-v', 'error', '-i', source, '-vf', f'fps=1/{interval},scale=300:-2,tile=4x3:padding=3',
              '-frames:v', '1', '-update', '1', output / 'contact-sheet.png'])
    metrics = media.ff(['-v', 'info', '-i', source, '-vf',
                        "select='gt(scene,0.30)',showinfo", '-an', '-f', 'null', '-'])
    cuts = [float(x) for x in re.findall(r'pts_time:([\d.]+)', metrics.stderr)]
    loudness = None
    if any(s['codec_type'] == 'audio' for s in metadata['streams']):
        result = media.ff(['-v', 'info', '-i', source, '-vn', '-af', 'ebur128', '-f', 'null', '-'], check=False)
        values = re.findall(r'I:\s+(-?[\d.]+) LUFS', result.stderr)
        loudness = float(values[-1]) if values else None
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-protocol_whitelist', 'file,pipe,crypto', '-i', str(source), '-vf', 'fps=1,scale=16:16', '-an',
        '-frames:v', '300', '-threads', '1', '-c:v', 'rawvideo', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], env=native_env(), timeout=180)
    colors = Counter(tuple((x // 32) * 32 + 16 for x in raw[i:i+3]) for i in range(0, len(raw), 3))
    palette = ['#%02x%02x%02x' % color for color, _ in colors.most_common(5)]
    def brightness(color):
        return sum(int(color[i:i+2], 16) * w for i, w in zip((1, 3, 5), (.2126, .7152, .0722)))
    bg = min(palette, key=brightness) if palette else '#11172A'
    accent = max(palette, key=brightness) if palette else '#35F2C5'
    profile = {'brand_suggestion': {'background': bg, 'accent': accent, 'text': '#FFFFFF'},
               'schema': 1, 'source_sha256': file_hash(source), 'duration': length,
               'resolution': [video['width'], video['height']], 'fps': video['avg_frame_rate'],
               'cuts': cuts, 'shot_lengths': [round(b-a, 3) for a, b in zip([0]+cuts, cuts+[length])],
               'palette': palette, 'integrated_lufs': loudness,
               'creative': {'composition': '', 'art_direction': '', 'camera': '', 'transitions': '',
                            'type': '', 'sound': '', 'structure': '', 'style': ''}}
    save(output / 'reference-profile.json', profile)
    return profile
