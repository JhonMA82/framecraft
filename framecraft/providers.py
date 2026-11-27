"""Remote contracts and durable execution with conservative ambiguity handling."""
import base64
import http.client
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .core import DATA, Error, digest, read, save
from .ledger import money


class RemoteError(Error):
    def __init__(self, operation, code=None):
        self.code = code
        self.operation = operation
        super().__init__(f'{operation}: HTTP {code}.' if code else f'{operation}: respuesta remota incierta.')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Transport:
    def __init__(self):
        self.opener = build_opener(NoRedirect)

    def call(self, method, url, headers=None, payload=None, output='json', destination=None):
        headers = dict(headers or {})
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
            headers['Content-Type'] = 'application/json'
        try:
            with self.opener.open(Request(url, data, headers, method=method), timeout=35) as response:
                if output == 'file':
                    with destination.open('wb') as stream:
                        total = 0
                        while chunk := response.read(1024 * 128):
                            total += len(chunk)
                            if total > 256 * 1024 * 1024:
                                raise RemoteError(method)
                            stream.write(chunk)
                    return None
                contents = response.read(12 * 1024 * 1024 + 1)
                if len(contents) > 12 * 1024 * 1024:
                    raise RemoteError(method)
                return json.loads(contents or b'{}') if output == 'json' else contents
        except HTTPError as ex:
            raise RemoteError(method, ex.code) from None
        except (ValueError, URLError, OSError, http.client.HTTPException):
            raise RemoteError(method) from None


def catalog():
    path = DATA / 'catalog.json'
    return read(path)['models']


def credentials(provider):
    name = {'fal': 'FAL_KEY', 'elevenlabs': 'ELEVENLABS_API_KEY'}[provider]
    key = os.environ.get(name)
    if not key:
        raise Error(f'Falta la variable de entorno {name}.')
    return {'Authorization': 'Key ' + key} if provider == 'fal' else {'xi-api-key': key}


def fal_url(value, host='queue.fal.run'):
    if not isinstance(value, str):
        raise RemoteError('URL del proveedor')
    url = urlsplit(value)
    allowed = url.hostname == host
    if host == 'fal.media':
        allowed = allowed or bool(url.hostname and (url.hostname.endswith('.fal.media') or url.hostname.endswith('.fal.ai')))
    if not (allowed and url.scheme == 'https' and not url.username and not url.password
            and url.netloc == url.hostname and not url.fragment):
        raise RemoteError('URL del proveedor')
    return value


def data_uri(path, mime):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise Error('El insumo para el proveedor supera los 8 MiB. Comprime o usa un recurso alojado y autorizado.')
    return 'data:' + mime + ';base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def choose(capability, settings, auth, previous=None, inventory=None):
    models = catalog() if inventory is None else inventory
    ranked = [(name, model) for name, model in models.items() if model['capability'] == capability
              and model['provider'] in auth['providers'] and model['provider'] in settings['providers'] and name in auth['models'] and name != previous]
    if previous and not auth['fallback']:
        raise Error('La autorización no admite fallback de proveedor o modelo.')
    preferred = settings['models'].get(capability)
    ranked.sort(key=lambda i: (i[0] != preferred, auth['models'][i[0]], -i[1]['quality'],
                               ['short', 'medium', 'long'].index(i[1]['latency'])))
    if not ranked:
        raise Error(f'No hay modelo autorizado para {capability}.')
    return ranked[0]


def input_for(capability, model, *, prompt='', text='', voice='Aria', language='es-MX',
              image=None, audio=None, video=None, seconds=5, aspect='9:16'):
    if capability == 'tts':
        if model['provider'] == 'elevenlabs':
            return {'text': text, 'model_id': model['endpoint'], 'language_code': language.split('-')[0]}
        return {'text': text, 'voice': voice, 'language_code': language.split('-')[0], 'timestamps': False}
    if capability == 'image':
        size = {'9:16': 'portrait_16_9', '16:9': 'landscape_16_9'}.get(aspect, 'square_hd')
        return {'prompt': prompt, 'image_size': size, 'num_images': 1, 'output_format': 'png'}
    if capability == 'image-video':
        return {'prompt': prompt, 'image_url': image, 'duration': '10' if seconds > 5 else '5'}
    if capability == 'video':
        if aspect not in {'9:16', '16:9', '1:1'}:
            raise Error('Kling text-to-video requiere formato 9:16, 16:9 o 1:1.')
        return {'prompt': prompt, 'duration': '10' if seconds > 5 else '5', 'aspect_ratio': aspect}
    if capability == 'avatar':
        return {'image_url': image, 'audio_url': audio}
    if capability == 'lip-sync':
        return {'video_url': video, 'audio_url': audio, 'sync_mode': 'cut_off'}
    if capability == 'image-edit':
        return {'prompt': prompt, 'image_urls': [image], 'num_images': 1, 'output_format': 'png', 'limit_generations': True}
    if capability == 'upscale':
        return {'image_url': image, 'upscale_factor': 2}
    if capability == 'music':
        return {'prompt': prompt, 'seconds_total': min(190, math.ceil(seconds))}
    if capability == 'sfx':
        return {'text': prompt, 'duration_seconds': min(30, math.ceil(seconds))}
    raise Error('Capacidad sin adaptador.')


class Provider:
    def __init__(self, transport=None, poll_seconds=2, poll_limit=300):
        self.http = transport or Transport()
        self.poll_seconds = poll_seconds
        self.poll_limit = poll_limit

    def price(self, name, model, payload, seconds, ceiling):
        if model['units'] == 'manual':
            return ceiling, 'tope manual'
        endpoint = 'https://api.fal.ai/v1/models/pricing?' + urlencode({'endpoint_id': model['endpoint']})
        response = self.http.call('GET', endpoint, credentials('fal'))
        if not isinstance(response, dict) or not isinstance(response.get('prices'), list):
            raise Error('Respuesta inválida de tarifas fal.')
        price = next((p for p in response['prices'] if isinstance(p, dict)
                      and p.get('endpoint_id') == model['endpoint']), None)
        if not price or price.get('currency') != 'USD':
            raise Error(f'Tarifa USD desconocida para {name}.')
        unit = str(price.get('unit')).lower().strip()
        units = model['units']
        if unit in {'request', 'requests', 'generation', 'generations', 'video', 'videos', 'audio'}:
            quantity = 1
        elif units == 'image' and unit in {'image', 'images', 'megapixel', 'megapixels'}:
            quantity = 2 if unit.startswith('megapixel') else 1
        elif units.endswith('seconds') and unit in {'second', 'seconds', 'video second', 'audio second', 'video seconds', 'audio seconds'}:
            quantity = math.ceil(seconds)
        elif units == 'characters' and unit in {'1000 characters', '1,000 characters', '1k characters', 'characters', 'character'}:
            count = len(payload['text'].encode('utf-8'))
            quantity = count if unit in {'characters', 'character'} else math.ceil(count / 1000)
        else:
            raise Error(f'Unidad de tarifa desconocida para {name}.')
        unit_price = money(price.get('unit_price'))
        if unit_price <= 0:
            raise Error(f'Tarifa no positiva para {name}.')
        return unit_price * quantity, 'tarifa consultada'

    def generate(self, *, ledger, auth, project, slot, name, model, payload, destination,
                 seconds=5, retry=False, voice_id=None):
        provider = model['provider']
        key = digest([project, slot, name, model, payload, voice_id])
        marker = destination.with_suffix(destination.suffix + '.json')
        if (marker.is_file() and destination.is_file() and destination.stat().st_size
                and read(marker).get('key') == key):
            return destination
        headers = credentials(provider)
        row = ledger.job(key)
        if row is None:
            amount, _ = self.price(name, model, payload, seconds, auth['models'][name])
            row = ledger.reserve(key, project, provider, name, amount, auth, retry)
        part = destination.with_suffix(destination.suffix + '.part')
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            if row is None:
                if provider == 'elevenlabs':
                    if not voice_id or not re.fullmatch(r'[A-Za-z0-9_-]{4,100}', voice_id):
                        ledger.update(key, 'rejected')
                        raise Error('ElevenLabs directo requiere voice como identificador de voz.')
                    url = 'https://api.elevenlabs.io/v1/text-to-speech/' + quote(voice_id) + '?output_format=mp3_44100_128'
                    try:
                        self.http.call('POST', url, headers, payload, 'file', part)
                    except RemoteError as exc:
                        self.record_submit_failure(ledger, key, exc)
                        raise
                    ledger.update(key, 'delivered')
                else:
                    try:
                        remote = self.http.call('POST', 'https://queue.fal.run/' + model['endpoint'], headers, payload)
                        self.validate_remote(remote)
                    except RemoteError as exc:
                        self.record_submit_failure(ledger, key, exc)
                        raise
                    ledger.update(key, 'queued', json.dumps(remote))
            elif row['state'] == 'rejected':
                # A prior definitive rejection stays definitive after a restart.
                raise RemoteError('rejected-submit', 422)
            elif not row['remote'] or row['state'] == 'failed-unknown':
                raise Error(f'Solicitud {key[:12]} en estado {row["state"]}. Consulta el historial y concilia antes de reenviar.')
            if provider == 'fal':
                remote = json.loads(ledger.job(key)['remote'])
                self.fetch(remote, headers, model['output'], part, ledger, key)
            if not part.is_file() or not part.stat().st_size:
                raise Error('El proveedor entregó un archivo vacío.')
            part.replace(destination)
            save(marker, {'key': key, 'provider': provider, 'model': name, 'endpoint': model['endpoint'],
                          'license': 'Términos del proveedor y del modelo aplicables al resultado'})
            return destination
        finally:
            part.unlink(missing_ok=True)

    @staticmethod
    def record_submit_failure(ledger, key, exc):
        # Keep transport timeouts, malformed acknowledgments and 5xx reserved.
        ledger.update(key, 'rejected' if exc.code in {400, 401, 402, 403, 404, 422, 429} else 'uncertain')

    @staticmethod
    def validate_remote(remote):
        if not isinstance(remote, dict) or not isinstance(remote.get('request_id'), str) or not remote['request_id']:
            raise RemoteError('Acuse de solicitud')
        for field in ('status_url', 'response_url', 'cancel_url'):
            fal_url(remote.get(field))

    def fetch(self, remote, headers, field, destination, ledger, key):
        self.validate_remote(remote)
        for _ in range(self.poll_limit):
            try:
                response = self.http.call('GET', remote['status_url'], headers)
            except RemoteError as exc:
                if exc.code is None or exc.code in {429, 500, 502, 503, 504}:
                    time.sleep(self.poll_seconds)
                    continue
                raise
            if not isinstance(response, dict):
                raise RemoteError('Estado de solicitud')
            if response.get('status') == 'COMPLETED':
                if response.get('error') or response.get('error_type'):
                    ledger.update(key, 'failed-unknown')
                    raise Error('El trabajo remoto terminó con error. La reserva se conserva hasta conciliar.')
                result = self.http.call('GET', remote['response_url'], headers)
                if not isinstance(result, dict):
                    raise RemoteError('Resultado de solicitud')
                item = result.get(field)
                if isinstance(item, list):
                    item = item[0] if item else None
                url = item.get('url') if isinstance(item, dict) else item
                self.http.call('GET', fal_url(url, 'fal.media'), output='file', destination=destination)
                row = ledger.job(key)
                if row['confirmed'] is None:
                    ledger.update(key, 'delivered')
                return
            if response.get('status') not in {'IN_PROGRESS', 'IN_QUEUE'}:
                raise RemoteError('Estado de solicitud')
            time.sleep(self.poll_seconds)
        raise Error('Tiempo de espera agotado. Reanuda para recuperar el trabajo ya enviado.')

    def cancel(self, ledger, key):
        row = ledger.job(key)
        if not row or row['state'] != 'queued' or not row['remote']:
            raise Error('La solicitud no tiene un trabajo cancelable.')
        remote = json.loads(row['remote'])
        self.validate_remote(remote)
        self.http.call('PUT', remote['cancel_url'], credentials('fal'))
