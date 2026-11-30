"""Tests import the pinned OpenMontage installation and invoke real native APIs."""
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from framecraft import montage, pipeline
from framecraft.core import Error, file_hash, read, save
from framecraft.providers import Provider, RemoteError

V = {'version':'1.0'}

FILES = tuple(sorted(montage.PATCHED))
PATCH_FILE = Path(__file__).resolve().parents[1] / 'integrations/openmontage/checkpoints.patch'


class PatchIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / 'home'
        self.checkout = self.home / 'upstream' / 'openmontage-test'
        for name in FILES:
            file = self.checkout / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('patched ' + name, encoding='utf-8')
        save(self.home / 'openmontage-runtime.json',
             {'commit': montage.PIN, 'checkout': self.checkout.name,
              'patch_sha256': file_hash(PATCH_FILE),
              'patched': {name: file_hash(self.checkout / name) for name in FILES}})
        self.patcher = patch.object(montage, 'HOME', self.home)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_location_accepts_intact_patch(self):
        self.assertEqual(montage.location(), self.checkout.resolve())

    def test_location_rejects_altered_file(self):
        (self.checkout / 'lib/checkpoint.py').write_text('reverted', encoding='utf-8')
        with self.assertRaisesRegex(Error, 'parche'):
            montage.location()

    def test_location_rejects_missing_file(self):
        (self.checkout / 'backlot/state.py').unlink()
        with self.assertRaisesRegex(Error, 'parche'):
            montage.location()

    def test_patch_targets_are_recorded(self):
        from integrations.openmontage.install_runtime import patched_files
        result = patched_files(self.checkout, PATCH_FILE)
        self.assertEqual(set(result), set(montage.PATCHED))
        self.assertEqual(result['lib/checkpoint.py'], file_hash(self.checkout / 'lib/checkpoint.py'))

    def test_marker_requires_all_patch_targets(self):
        marker = read(self.home / 'openmontage-runtime.json')
        marker['patched'].pop('backlot/ui/board.js')
        save(self.home / 'openmontage-runtime.json', marker)
        with self.assertRaisesRegex(Error, 'marcador'):
            montage.location()

    def test_marker_patch_hash_mismatch_is_rejected(self):
        marker = read(self.home / 'openmontage-runtime.json')
        marker['patch_sha256'] = '0' * 64
        save(self.home / 'openmontage-runtime.json', marker)
        with self.assertRaisesRegex(Error, 'parche'):
            montage.location()

    def test_canonical_checkout_without_marker_is_not_trusted(self):
        (self.home / 'openmontage-runtime.json').unlink()
        shutil.copytree(self.checkout, self.home / 'upstream' / ('openmontage-' + montage.PIN))
        with self.assertRaisesRegex(Error, 'parche'):
            montage.location()


@unittest.skipUnless(Path(montage.interpreter()).is_file(), 'requires installed OpenMontage')
class OpenMontageIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.patch = patch.object(montage, 'root', return_value=self.base)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.id = 'native-test-' + uuid4().hex[:8]
        self.project = self.base / self.id

    def start(self, *extra):
        return montage.dispatch(['start', self.id, 'Una comparación editorial', '--style', 'editorial-collage', *extra])

    def call(self, op, *args):
        return montage.dispatch([op, self.id, *args])

    def submit(self, **artifacts):
        path = self.base/'request.json'
        save(path, artifacts)
        return self.call('submit', str(path))

    @staticmethod
    def brief():
        return V | {'title':'Comparación','hook':'Los grupos difieren','key_points':['Dato inicial'],
                    'tone':'editorial','style':'informativo','target_platform':'generic','target_duration_seconds':30}

    def advance(self):
        self.submit(brief=self.brief())
        self.submit(script=V | {'title':'Comparación','total_duration_seconds':30,
                                'sections':[{'id':'s1','text':'Un dato','start_seconds':0,'end_seconds':30}]})
        self.submit(scene_plan=V | {'scenes':[{'id':'s1','type':'diagram','description':'Caso',
                                             'start_seconds':0,'end_seconds':30}]})

    def test_initial_gate_and_native_resume(self):
        self.assertEqual(self.start()['stage'],'idea')
        with self.assertRaisesRegex(Error,'Autoriza'):
            self.submit(brief=self.brief())
        self.call('authorize')
        self.submit(brief=self.brief())
        cp=read(self.project/'checkpoint_idea.json')
        self.assertFalse(cp['human_approved'])
        self.assertEqual(cp['metadata']['delegated_approval']['issuer'],'framecraft')
        self.assertEqual(self.call('next')['stage'],'script')
        board = self.call('state')
        self.assertEqual(board['artifacts']['brief']['title'], 'Comparación')
        self.assertTrue(board['stages'][0]['delegated_approval'])
        self.assertFalse(board['stages'][0]['gate_skipped'])
        self.call('invalidate','idea')
        self.assertEqual(self.call('next')['stage'],'idea')

    def test_interactive_approval_uses_native_gate(self):
        self.start('--autonomy','director')
        self.call('authorize')
        result = self.submit(brief=self.brief())
        self.assertEqual(result['status'],'awaiting_human')
        self.assertEqual(self.call('next')['stage'],'idea')
        self.call('approve')
        cp=read(self.project/'checkpoint_idea.json')
        self.assertTrue(cp['human_approved'])
        self.assertNotIn('delegated_approval',cp.get('metadata',{}))

    def test_batch_shares_authorization(self):
        entries = self.base/'batch.json'
        ids = [self.id + '-a', self.id + '-b']
        save(entries, [{'id': name, 'intent': 'Comparación de datos'} for name in ids])
        batch = montage.dispatch(['batch',str(entries),'--group','shared-test'])
        self.assertEqual(batch['authorize_from'], ids[0])
        auth = montage.dispatch(['authorize', ids[0], '--usd','0.10','--cap','native-flux=0.05'])
        ledger = pipeline.project_ledger(self.base/ids[1],pipeline.project_state(self.base/ids[1]))
        self.assertEqual(ledger.policy(),auth)
        self.assertIsNone(ledger.reserve('one',ids[0],'fal','native-flux',50000,auth))
        with self.assertRaisesRegex(Error,'excede'):
            ledger.reserve('two',ids[1],'fal','native-flux',50000,auth)

    def test_native_ffmpeg_assembly(self):
        from framecraft import media

        self.start('--renderer','ffmpeg','--duration','3','--width','320','--height','568','--fps','24')
        self.call('authorize')
        brief = self.brief() | {'target_duration_seconds':3}
        self.submit(brief=brief)
        self.submit(script=V | {'title':'Prueba','total_duration_seconds':3,
                                'sections':[{'id':'s1','text':'Short test','start_seconds':0,'end_seconds':3}]})
        self.submit(scene_plan=V | {'scenes':[{'id':'s1','type':'broll','description':'Señal de calibración',
                                             'start_seconds':0,'end_seconds':3}]})
        output=self.project/'assets/test.mp4'
        media.ff(['-v','error','-f','lavfi','-i','testsrc=size=320x568:rate=24:duration=3',
                  '-f','lavfi','-i','sine=frequency=300:duration=3','-pix_fmt','yuv420p',
                  '-c:v','libx264','-c:a','aac','-threads','2',output])
        self.submit(asset_manifest=V | {'assets':[{'id':'clip','type':'video','path':'assets/test.mp4',
                                                      'source_tool':'FFmpeg fixture','scene_id':'s1'}]})
        self.submit(edit_decisions=V | {'render_runtime':'ffmpeg','renderer_family':'documentary-montage','cuts':[
            {'id':'s1','source':'clip','in_seconds':0,'out_seconds':3}]})
        result = self.call('render')
        self.assertTrue(Path(result['candidate']).is_file())
        self.assertEqual(result['render_report']['metadata']['renderer'],'ffmpeg')
        technical = result['render_report']['metadata']['framecraft_quality']
        self.assertTrue(technical['passed'])
        paths = [row['path'] for row in technical['review_frames'][:4]]
        # Synthetic review verifies the gate, not creative quality.
        review = V | {'output_path':'renders/candidate.mp4','status':'pass','issues_found':[],
                      'checks':{'technical_probe':{},'visual_spotcheck':{'frames_sampled':4,'frame_paths':paths},
                                'audio_spotcheck':{},'promise_preservation':{},'subtitle_check':{}}}
        rubric = {name:{'score':5,'evidence':'Fixture técnico: revisión sintética de prueba'} for name in
                  ('narrativa','hook','arte','legibilidad','ritmo','animacion','transiciones','sonido','continuidad','sincronia')}
        with self.assertRaisesRegex(Error,'hash'):
            self.submit(final_review=review, creative_observations=rubric, review_candidate_sha256='0'*64)
        self.submit(final_review=review, creative_observations=rubric,
                    review_candidate_sha256=technical['candidate_sha256'])
        self.assertEqual(self.call('next')['stage'],'publish')
        self.submit(local_export=True)
        manifest = read(self.project/'production-manifest.json')
        self.assertEqual(manifest['video_sha256'],technical['candidate_sha256'])
        self.assertIsNone(self.call('next')['stage'])
        for name in manifest['files']:
            self.assertTrue((self.project/name).is_file(), name)

    def test_native_profile_routes_and_resource_resolution(self):
        from framecraft.core import styles
        self.assertEqual(set(styles()), set(montage.ROUTES))
        for style, (expected_pipeline, expected_renderer) in montage.ROUTES.items():
            with self.subTest(style=style):
                name = self.id+'-'+style
                result = montage.dispatch(['start', name, 'Prueba de selección de perfil', '--style', style])
                self.assertEqual(result['pipeline'],expected_pipeline)
                self.assertEqual(result['renderer'],expected_renderer)
                self.assertTrue(result['stage'])
                resources = montage.resolve_resources(style, 'proposal')
                self.assertFalse(resources['issues'])
                self.assertTrue(resources['groups'])

    def test_actual_native_model_contract_and_simulated_billing(self):
        self.start()
        self.call('authorize','--usd','0.10','--cap','native-flux=0.05')
        self.advance()
        payload = {'slot':'graphic','capability':'image','prompt':'Illustration for a local test'}
        state = pipeline.project_state(self.project)
        auth = pipeline.project_ledger(self.project,state).policy()

        def failure(method, *args, **kwargs):
            if method == 'GET':
                return {'prices':[{'endpoint_id':'blackforestlabs/flux-3/text-to-image',
                                   'currency':'USD','unit':'image','unit_price':.04}]}
            self.assertIn('blackforestlabs/flux-3/text-to-image',args[0])
            self.assertEqual(args[-1]['resolution'],'768sq')
            raise RemoteError('POST')

        provider = Provider()
        with patch('framecraft.providers.Provider',return_value=provider), patch.object(provider.http,'call',side_effect=failure) as request, \
                patch.dict('os.environ',{'FAL_KEY':'test-local'}):
            with self.assertRaises(RemoteError):
                montage.generate(self.project,state,'assets',payload,auth)
            with self.assertRaisesRegex(Error,'uncertain'):
                montage.generate(self.project,state,'assets',payload,auth)
            self.assertEqual(sum(call.args[0]=='POST' for call in request.call_args_list),1)

        outstanding = pipeline.project_ledger(self.project,state).report(self.project.name)
        self.assertEqual(outstanding['reserved'],40000)
