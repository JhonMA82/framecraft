import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from framecraft import media, montage, montage_worker, pipeline, reference
from framecraft.core import Error, config, digest, read, route, save, styles, validate_plan
from framecraft.ledger import Ledger, money
from framecraft.providers import Provider, RemoteError, catalog, choose, input_for

ROOT = Path(__file__).resolve().parents[1]
QUEUED = {
    'request_id': 'fixture-job', 'status_url': 'https://queue.fal.run/example/jobs/1/status',
    'cancel_url': 'https://queue.fal.run/example/jobs/1/cancel',
    'response_url': 'https://queue.fal.run/example/jobs/1',
}
SCORES = {k: 4 for k in ('clarity', 'hook', 'continuity', 'composition', 'legibility', 'pace',
                         'transitions', 'sound', 'character_consistency', 'style')}


class MockTransport:
    def __init__(self, media_path=None):
        self.operations = []
        self.submit_error = None
        self.status = 'COMPLETED'
        self.status_error = None
        self.result = {'images': [{'url': 'https://v3.fal.media/result.png'}]}
        self.media_path = media_path

    def call(self, method, url, headers=None, payload=None, output='json', destination=None):
        self.operations.append((method, url, payload))
        if url.startswith('https://api.fal.ai'):
            return {'prices': [{'endpoint_id': 'fal-ai/flux/schnell', 'unit_price': .003,
                                'unit': 'megapixels', 'currency': 'USD'}]}
        if output == 'file':
            if self.media_path:
                shutil.copyfile(self.media_path, destination)
            else:
                destination.write_bytes(b'synthetic fixture')
            return None
        if method == 'POST':
            if self.submit_error:
                raise self.submit_error
            return QUEUED
        if url == QUEUED['status_url']:
            if self.status_error:
                raise self.status_error
            return {'status': self.status}
        if url == QUEUED['response_url']:
            return self.result
        if method == 'PUT':
            return {}
        raise AssertionError(url)


class Setup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = patch.dict(os.environ, {'FAL_KEY': 'test-no-network', 'ELEVENLABS_API_KEY': 'test-no-network'})
        self.env.start()
        self.addCleanup(self.env.stop)


class Contracts(Setup):
    def setUp(self):
        super().setUp()
        self.ledger = Ledger(self.root / 'cost.sqlite3')
        self.authorization = {'models': {'flux': 20000}, 'providers': ['fal'], 'budget': 40000, 'reserve_pct': 25,
                              'regeneration': True, 'fallback': False, 'min_quality': 3, 'expires': time.time() + 60}
        self.ledger.bind_policy(self.authorization)
        self.transport = MockTransport()
        self.provider = Provider(self.transport, poll_seconds=0, poll_limit=2)
        self.model = catalog()['flux']
        self.job = dict(ledger=self.ledger, auth=self.authorization, project='test', slot='test:0',
                        name='flux', model=self.model, payload=input_for('image', self.model, prompt='target'),
                        destination=self.root / 'output.png')

    def posts(self):
        return [item for item in self.transport.operations if item[0] == 'POST']

    def test_modes_profiles_and_plan_validation(self):
        self.assertEqual(route('gráfica de estadísticas'), 'data-storytelling')
        self.assertEqual(route('terremoto'), 'science-3d')
        self.assertEqual(len(styles()), 14)
        plan = read(ROOT / 'examples/editorial.json')
        validate_plan(plan, config())
        plan['scenes'][0]['illustrative'] = False
        with self.assertRaisesRegex(Error, 'fuentes'):
            validate_plan(plan, config())
        with self.assertRaises(Error):
            money(float('nan'))

    def test_fal_payload_status_fetch_and_cache(self):
        path = self.provider.generate(**self.job)
        self.assertEqual(path.read_bytes(), b'synthetic fixture')
        self.assertEqual(self.posts()[0][2]['num_images'], 1)
        self.assertEqual(self.provider.generate(**self.job), path)
        self.assertEqual(len(self.posts()), 1)
        report = self.ledger.report()
        self.assertEqual(report['confirmed'], 0)
        self.assertEqual(report['unknown_upper_estimate'], 6000)

    def test_timeout_resumes_same_job_and_cancel(self):
        self.transport.status = 'IN_QUEUE'
        with self.assertRaisesRegex(Error, 'Tiempo'):
            self.provider.generate(**self.job)
        item = self.ledger.report()['jobs'][0]
        self.assertEqual(item['state'], 'queued')
        self.provider.cancel(self.ledger, item['key'])
        self.assertIn(('PUT', QUEUED['cancel_url'], None), self.transport.operations)
        self.transport.status = 'COMPLETED'
        self.provider.generate(**self.job)
        self.assertEqual(len(self.posts()), 1)

    def test_ambiguous_submission_does_not_resend(self):
        self.transport.submit_error = RemoteError('POST')
        with self.assertRaises(RemoteError):
            self.provider.generate(**self.job)
        with self.assertRaisesRegex(Error, 'uncertain'):
            self.provider.generate(**self.job)
        self.assertEqual(len(self.posts()), 1)
        self.assertEqual(self.ledger.report()['reserved'], 6000)

    def test_auth_failure_rate_limit_or_missing_result(self):
        for i, code in enumerate([401, 429, 422, 500]):
            with self.subTest(code=code):
                self.transport.submit_error = RemoteError('POST', code)
                with self.assertRaises(RemoteError):
                    self.provider.generate(**(self.job | {'slot': str(i)}))
        self.assertEqual([x['state'] for x in self.ledger.report()['jobs']],
                         ['rejected', 'rejected', 'rejected', 'uncertain'])
        self.transport.submit_error = None
        self.transport.result = {}
        with self.assertRaises(RemoteError):
            self.provider.generate(**self.job)
        self.assertEqual(self.ledger.report()['jobs'][-1]['state'], 'queued')

    def test_does_not_forward_credentials_to_asset_hosts(self):
        self.transport.result = {'images': [{'url': 'https://not-fal.example/file'}]}
        with self.assertRaises(RemoteError):
            self.provider.generate(**self.job)
        self.assertFalse(any('not-fal.example' in x[1] for x in self.transport.operations))

    def test_concurrent_budget_and_reservation(self):
        def reserve(n):
            try:
                return self.ledger.reserve(str(n), 'test', 'fal', 'flux', 6000, self.authorization) is None
            except Error:
                return False
        with concurrent.futures.ThreadPoolExecutor(8) as workers:
            result = list(workers.map(reserve, range(12)))
        self.assertEqual(sum(result), 5)
        self.assertEqual(self.ledger.report()['reserved'], 30000)
        with self.assertRaises(Error):
            self.ledger.reserve('over', 'test', 'fal', 'flux', 12000, self.authorization, retry=True)

    def test_revocation_and_fallback_selection(self):
        auth = self.authorization | {'providers':['fal', 'elevenlabs'],
                                     'models': {'voice-fal': 10000, 'voice-eleven': 20000}}
        with self.assertRaisesRegex(Error, 'fallback'):
            choose('tts', config(), auth, 'voice-fal')
        self.assertEqual(choose('tts', config() | {'providers':['fal', 'elevenlabs']}, auth | {'fallback': True}, 'voice-fal')[0],
                         'voice-eleven')
        self.ledger.bind_policy(self.authorization | {'budget': 0})
        with self.assertRaisesRegex(Error, 'cambió'):
            self.ledger.reserve('over', 'test', 'fal', 'flux', 6000, self.authorization)

    def test_provider_fallback_execution(self):
        path = self.root / 'fallback'
        settings = config() | {'providers': ['fal', 'elevenlabs'], 'models': {'tts': 'voice-fal'},
                               'voice': 'ExampleVoice123'}
        pipeline.initialize(path, 'Historia', settings=settings)
        save(path / 'plan.json', read(ROOT / 'examples/history.json'))
        fake = MockTransport()
        fake.submit_error = RemoteError('POST', 401)
        provider = Provider(fake)
        # Keep documented billing adapter behavior separate from a real account.
        with patch.object(provider, 'price', return_value=(3000, 'fixture')):
            for allowed in (False, True):
                pipeline.authorize(path, '.25', {'voice-fal': '.05', 'voice-eleven': '.06'}, fallback=allowed)
                production = pipeline.Production(path, provider)
                if allowed:
                    result = production.audio(production.plan['scenes'][0])
                    self.assertTrue(result.is_file())
                    self.assertEqual(production.fallbacks[0]['to'], 'voice-eleven')
                else:
                    with self.assertRaises(RemoteError):
                        production.audio(production.plan['scenes'][0])

    def test_no_keys_cannot_generate(self):
        path = self.root / 'no-keys'
        pipeline.initialize(path, 'Tema', settings=config())
        save(path / 'plan.json', read(ROOT / 'examples/science.json'))
        with self.assertRaisesRegex(Error, 'autorización'):
            pipeline.Production(path).gate()
        pipeline.authorize(path, '.25', {'voice-fal': '.05', 'studio-music': '.06'})
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(Error, 'FAL_KEY'):
            pipeline.Production(path).gate()

    def test_assisted_and_director(self):
        for mode in ['director', 'assisted']:
            path = self.root / mode
            pipeline.initialize(path, 'Tema', settings=config() | {'autonomy': mode}, fixture=True)
            plan = read(ROOT / 'examples/science.json')
            save(path / 'plan.json', plan)
            with self.assertRaisesRegex(Error, 'aprobación creativa'):
                pipeline.Production(path).gate()
            pipeline.approve_plan(path)
            pipeline.Production(path).gate()
            plan['direction'] = 'Nueva paleta'
            save(path / 'plan.json', plan)
            with self.assertRaises(Error):
                pipeline.Production(path).gate()


class BatchReceipt(unittest.TestCase):
    def test_reauthorization_invalidates_receipt_and_keeps_commitment(self):
        with tempfile.TemporaryDirectory() as temp:
            projects = Path(temp)
            project = projects / 'ep-1'
            project.mkdir()
            save(project / 'project-manifest.json', {'scope': 'batch-serie'})
            other = projects / 'ep-2'
            other.mkdir()
            save(other / 'project-manifest.json', {'scope': 'batch-serie'})
            state = {'scope': 'batch-serie',
                     'montage': {'pipeline': 'animated-explainer', 'renderer': 'remotion'}}
            ledger = Ledger(projects / '.billing' / 'batch-serie.sqlite3')
            auth = {
                'budget': money('20'), 'models': {'native-flux': money('5')},
                'providers': ['fal'], 'reserve_pct': 0, 'regeneration': True,
                'fallback': False, 'min_quality': 3, 'expires': time.time() + 3600,
                'production': {'pipelines': ['animated-explainer'], 'renderers': ['remotion']},
            }
            ledger.bind_policy(auth)
            ledger.reserve('job-1', 'ep-1', 'fal', 'native-flux', money('5'), auth)
            request = {'scope': 'batch-serie', 'id': 'ep-1', 'stage': 'proposal',
                       'pipeline': 'animated-explainer', 'renderer': 'remotion'}
            token = montage.receipt(project, state, 'proposal')
            self.assertEqual(montage_worker.verify_receipt(projects, request | {'receipt': token})['budget'],
                             auth['budget'])

            # Misma vigencia: el único cambio es el presupuesto, así que solo la huella puede rechazar.
            renewed = auth | {'budget': money('19')}
            ledger.bind_policy(renewed)
            with self.assertRaisesRegex(ValueError, 'cambió'):
                montage_worker.verify_receipt(projects, request | {'receipt': token})
            refreshed = montage.receipt(project, state, 'proposal')
            montage_worker.verify_receipt(projects, request | {'receipt': refreshed})

            # El gasto completado también bloquea un presupuesto inferior; el igual se acepta.
            ledger.update('job-1', 'delivered', confirmed=money('5'))
            with self.assertRaisesRegex(Error, 'inferior'):
                ledger.bind_policy(renewed | {'budget': money('4')})
            ledger.bind_policy(renewed | {'budget': money('5')})
            self.assertEqual(ledger.policy()['budget'], money('5'))
            report = ledger.report()
            self.assertEqual(report['reserved'], 0)
            self.assertEqual(report['confirmed'], money('5'))

            # Otra política de alcance con la misma huella: borrar la comprobación del manifiesto
            # haría que este recibo se aceptara contra el ledger equivocado.
            Ledger(projects / '.billing' / 'batch-otra.sqlite3').bind_policy(renewed | {'budget': money('5')})
            current = montage.receipt(project, state, 'proposal')
            plain = request | {'receipt': current}
            for change in ({'scope': 'batch-otra'}, {'id': 'ep-2'}, {'stage': 'edit'},
                           {'pipeline': 'animation'}, {'renderer': 'hyperframes'}):
                with self.assertRaisesRegex(ValueError, 'cambió|inválido|no cubre'):
                    montage_worker.verify_receipt(projects, plain | change)

            # Huella y vigencia coinciden; solo la ventana temporal puede rechazar.
            expired = renewed | {'budget': money('5'), 'expires': time.time() - 1}
            ledger.bind_policy(expired)
            stale = {'issuer': 'framecraft', 'project_id': 'ep-1', 'stage': 'proposal',
                     'policy_digest': digest(expired), 'issued': time.time() - 100,
                     'expires': expired['expires']}
            with self.assertRaisesRegex(ValueError, 'expiró|cambió'):
                montage_worker.verify_receipt(projects, request | {'receipt': stale})


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
class EndToEnd(Setup):
    def cli(self, *args, expected=0):
        env = {k: v for k, v in os.environ.items() if k not in {'FAL_KEY', 'ELEVENLABS_API_KEY'}}
        env['FRAMECRAFT_HOME'] = str(self.root / 'home')
        result = subprocess.run([os.sys.executable, '-m', 'framecraft', *args], cwd=ROOT, env=env,
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, expected, result.stderr)
        return json.loads(result.stdout) if expected == 0 else result.stderr

    def review(self, project):
        review = self.root / 'review.json'
        save(review, {'scores': SCORES, 'critical': [], 'notes': 'Revisión sintética firmada por la prueba.',
                      'reviewer': 'suite local'})
        return self.cli('review', project, str(review))

    def test_four_completed_exports_and_reference(self):
        projects = self.root / 'home' / 'projects'
        for case in ['science', 'history', 'editorial', 'story']:
            with self.subTest(case=case):
                path = projects / case
                job = self.cli('demo', '--case', case, '--output', str(path))
                self.assertEqual(job['state'], 'awaiting-review')
                self.assertEqual(self.review(case)['state'], 'complete')
                self.assertTrue(read(path / 'quality-report.json')['technical']['passed'])
                for output in ['final.mp4', 'thumbnail.png', 'subtitles.srt', 'script.md', 'storyboard.json',
                               'description.txt', 'sources.json', 'cost-report.json', 'editable-project/timeline.json']:
                    self.assertGreater((path / output).stat().st_size, 0)
        reference_path = projects / 'science' / 'final.mp4'
        info = self.cli('reference', str(reference_path), 'science-look')
        self.assertAlmostEqual(info['duration'], 12, delta=.2)
        self.assertTrue(info['palette'])
        self.assertTrue((self.root / 'home/references/science-look/contact-sheet.png').is_file())
        data = self.cli('new', 'Un video original', '--reference', 'science-look')
        self.assertEqual(data['settings']['brand'], info['brand_suggestion'])

    def test_resume_and_selective_regeneration(self):
        path = self.root / 'home/projects/recovery'
        self.cli('demo', '--output', str(path))
        self.review('recovery')
        first = path / 'editable-project/falla/scene.mp4'
        second = path / 'editable-project/ondas/scene.mp4'
        before = (first.stat().st_mtime_ns, second.stat().st_mtime_ns)
        manifest = read(path / 'project-manifest.json')
        save(path / 'project-manifest.json', manifest | {'state': 'running', 'checkpoint': 'composition'})
        self.assertEqual(self.cli('resume', 'recovery')['state'], 'awaiting-review')
        self.assertEqual(first.stat().st_mtime_ns, before[0])
        self.cli('regenerate', 'recovery', 'ondas')
        self.assertEqual(first.stat().st_mtime_ns, before[0])
        self.assertGreater(second.stat().st_mtime_ns, before[1])
        self.review('recovery')

    def test_batch_channel_with_local_audio(self):
        profile = self.root / 'channel.json'
        save(profile, {'width': 320, 'height': 568, 'fps': 15, 'duration': 6, 'audience': 'Estudiantes'})
        self.cli('channel', 'historia', '--file', str(profile))
        save(self.root / 'batch.json', [{'id': f'part-{i}', 'intent': 'Historia'} for i in (1, 2)])
        result = self.cli('batch', 'history', str(self.root / 'batch.json'), '--channel', 'historia')
        for i, path in enumerate(map(Path, result['projects']), 1):
            plan = read(ROOT / 'examples/history.json')
            scene = plan['scenes'][0]
            plan['scenes'] = [scene]
            scene['audio'] = 'provided.wav'
            media.voice_fixture(path / 'inputs' / 'provided.wav', scene['speech'])
            save(path / 'plan.json', plan)
        result = self.cli('batch-run', 'history')
        self.assertEqual([x['state'] for x in result], ['awaiting-review', 'awaiting-review'])
        self.review('part-1')
        self.review('part-2')

    def test_installer_idempotence_preserves_profile_and_skill_paths(self):
        workspace = self.root / 'workspace with spaces'
        env = os.environ | {'FRAMECRAFT_HOME': str(self.root / 'installed')}
        command = [os.sys.executable, 'install.py', '--legacy-only', '--project-local', str(workspace)]
        subprocess.run(command, cwd=ROOT, env=env, check=True, capture_output=True)
        config_file = self.root / 'installed/config.json'
        save(config_file, {'schema': 1, 'language': 'es-MX', 'duration': 11})
        original = config_file.read_bytes()
        subprocess.run(command, cwd=ROOT, env=env, check=True, capture_output=True)
        self.assertEqual(config_file.read_bytes(), original)
        installed = []
        for agent in ('.omp', '.agents', '.claude', '.opencode'):
            installed.append((workspace / agent / 'skills/framecraft-director/SKILL.md').read_bytes())
        for skill in installed[1:]:
            self.assertEqual(installed[0], skill)
        self.assertNotIn(b'FRAMECRAFT_CLI_PATH', installed[0])
        command = (workspace / '.opencode/commands/framecraft-director.md').read_text(encoding='utf-8')
        self.assertIn('$ARGUMENTS', command)

    def test_installer_opencode_only_installs_skill_and_command(self):
        workspace = self.root / 'opencode workspace'
        env = os.environ | {'FRAMECRAFT_HOME': str(self.root / 'opencode-installed')}
        command = [os.sys.executable, 'install.py', '--legacy-only', '--agents', 'opencode',
                   '--project-local', str(workspace)]
        subprocess.run(command, cwd=ROOT, env=env, check=True, capture_output=True)
        skill = workspace / '.opencode/skills/framecraft-director/SKILL.md'
        self.assertTrue(skill.is_file())
        self.assertNotIn(b'FRAMECRAFT_CLI_PATH', skill.read_bytes())
        template = (workspace / '.opencode/commands/framecraft-director.md').read_text(encoding='utf-8')
        self.assertIn('$ARGUMENTS', template)
        for agent in ('.omp', '.agents', '.claude'):
            self.assertFalse((workspace / agent).exists())

    def test_two_stage_remote_video_composes_with_local_narration(self):
        folder = self.root / 'hybrid'
        settings = config() | {'width': 320, 'height': 568, 'fps': 15, 'duration': 6,
                               'renderer': 'ffmpeg', 'encoder': 'cpu'}
        pipeline.initialize(folder, 'Vídeo de prueba', settings=settings)
        plan = read(ROOT / 'examples/history.json')
        scene = plan['scenes'][0] | {'technique': 'image-video', 'prompt': 'A test city gate.',
                                     'motion_prompt': 'A restrained camera move.', 'audio': 'voice.wav'}
        plan['scenes'] = [scene]
        save(folder / 'plan.json', plan)
        media.voice_fixture(folder / 'inputs/voice.wav', scene['speech'])
        mock_png = self.root / 'image.png'
        mock_video = self.root / 'video.mp4'
        media.ff(['-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x403070:size=320x568',
                  '-frames:v', '1', '-update', '1', mock_png])
        media.ff(['-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=320x568:rate=15:duration=5',
                  '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-threads', '2', mock_video])

        class HybridTransport(MockTransport):
            def call(self, method, url, headers=None, payload=None, output='json', destination=None):
                if method == 'POST':
                    self.is_video = 'image-to-video' in url
                    if self.is_video:
                        assert payload['image_url'].startswith('data:image/png;base64,')
                        self.result = {'video': {'url': 'https://v3.fal.media/video.mp4'}}
                        self.media_path = mock_video
                    else:
                        self.result = {'images': [{'url': 'https://v3.fal.media/image.png'}]}
                        self.media_path = mock_png
                return super().call(method, url, headers, payload, output, destination)

        provider = Provider(HybridTransport(), poll_seconds=0)
        pipeline.authorize(folder, '.25', {'flux': '.03', 'kling-motion': '.07'})
        with patch.object(provider, 'price', return_value=(5000, 'fixture')):
            production = pipeline.Production(folder, provider)
            production.execute()
        self.assertTrue(read(folder / 'quality-report.json')['technical']['passed'])
        self.assertEqual(len(read(folder / 'cost-report.json')['jobs']), 2)

    def test_production_using_provider_contracts_and_real_media(self):
        path = self.root / 'remote'
        settings = config() | {'width': 320, 'height': 568, 'fps': 15, 'duration': 6, 'encoder': 'cpu'}
        pipeline.initialize(path, 'Historia', settings=settings)
        plan = read(ROOT / 'examples/history.json')
        plan['scenes'] = [plan['scenes'][0]]
        save(path / 'plan.json', plan)
        wav = self.root / 'mock-voice.wav'
        media.voice_fixture(wav, plan['scenes'][0]['speech'])
        transport = MockTransport(wav)
        transport.result = {'audio': {'url': 'https://v3.fal.media/voice.wav'}}
        provider = Provider(transport, poll_seconds=0)
        pipeline.authorize(path, '.25', {'voice-fal': '.05'})
        with patch.object(provider, 'price', return_value=(5000, 'fixture')):
            production = pipeline.Production(path, provider)
            production.execute()
            production.review({'scores': SCORES, 'critical': [], 'notes': 'Informe de prueba.',
                               'reviewer': 'suite local'})
        self.assertTrue((path / 'final.mp4').is_file())
        self.assertEqual(read(path / 'cost-report.json')['unknown_upper_estimate'], 5000)
