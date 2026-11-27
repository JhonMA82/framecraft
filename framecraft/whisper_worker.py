"""Isolate CTranslate2 crashes so the parent can recover."""
import json
import subprocess
import sys

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel

audio, name, device, language = sys.argv[1:]
if device == 'auto':
    device = 'cuda' if ctranslate2.get_cuda_device_count() else 'cpu'
revision = '536b0662742c02347bc0e980a01041f333bce120' if name == 'small' else None
model = WhisperModel(name, device=device, compute_type='float16' if device == 'cuda' else 'int8',
                     revision=revision)
pcm = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe,crypto',
                               '-i', audio, '-map', '0:a:0', '-ac', '1', '-ar', '16000',
                               '-f', 'f32le', '-'])
samples = np.frombuffer(pcm, dtype='<f4')
segments, info = model.transcribe(samples, language=language, word_timestamps=True, vad_filter=True)
words = [{'word': w.word, 'start': w.start, 'end': w.end} for s in segments for w in s.words]
print('FRAMECRAFT_TRANSCRIPT ' + json.dumps({'device': device, 'language': info.language, 'words': words}, ensure_ascii=False))
